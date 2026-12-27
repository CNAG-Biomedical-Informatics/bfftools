"""VRS Alleles for biallelic VCF sequence variants."""

from __future__ import annotations

import base64
import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any


@lru_cache(maxsize=1)
def _assembly_sequences() -> dict:
    # Primary contigs of the three bundle FASTAs, computed with _accession.
    path = Path(__file__).with_name("resources") / "refget.json"
    return json.loads(path.read_bytes())


def _accession(fasta, name: str, length: int) -> str:
    """refget sha512t24u, in bounded blocks even for chromosome 1."""
    digest = hashlib.sha512()
    block = 1 << 20
    for start in range(0, length, block):
        bases = fasta.fetch(name, start, min(start + block, length))
        digest.update(bases.upper().encode("ascii"))
    return "SQ." + base64.urlsafe_b64encode(digest.digest()[:24]).decode("ascii")


class FastaReference:
    """Expose the indexed annotation FASTA to VRS-Python without SeqRepo."""

    def __init__(self, path: Path):
        import pysam

        if not Path(str(path) + ".fai").is_file():
            raise ValueError(f"Missing FASTA index: {path}.fai")
        self.fasta = pysam.FastaFile(str(path))
        self.sequences: dict[str, tuple[str, int]] = {}
        self.name = ""
        self.accession = ""
        self.length = 0
        self.offset = 0
        self.block = ""

    def close(self) -> None:
        self.fasta.close()

    def select(self, name: str) -> tuple[str, int]:
        if name != self.name:
            if name not in self.sequences:
                if name not in self.fasta.references:
                    raise ValueError(f"VCF contig {name!r} is not in the reference FASTA")
                length = self.fasta.get_reference_length(name)
                self.sequences[name] = (_accession(self.fasta, name, length), length)
            self.name = name
            self.accession, self.length = self.sequences[name]
            self.block = ""
        return self.accession, self.length

    def get_metadata(self, identifier: str) -> dict:
        if identifier != "ga4gh:" + self.accession:
            raise KeyError(identifier)
        return {"length": self.length}

    def get_sequence(self, identifier: str, start: int, end: int) -> str:
        if identifier != "ga4gh:" + self.accession:
            raise KeyError(identifier)
        # Nearby variants and the normalizer's single-base lookups share a window.
        if not (self.offset <= start <= end <= self.offset + len(self.block)):
            self.offset = max(0, start - 4096)
            stop = min(self.length, max(end, start + 65536))
            self.block = self.fasta.fetch(self.name, self.offset, stop).upper()
        return self.block[start - self.offset : end - self.offset]


def _normalize(allele: dict, reference: FastaReference) -> dict:
    from ga4gh.vrs import models, normalize

    result = normalize(models.Allele(**allele), reference).model_dump(exclude_none=True)
    state = result["state"]
    loc = result["location"]
    # VRS 2.1 requires the shortest repeat for reference-derived insertions.
    # VRS-Python 2.3 uses the longest. Remove when ga4gh/vrs-python#690 ships.
    if state["type"] == "ReferenceLengthExpression" and state["length"] > loc["end"] - loc["start"]:
        size = state["repeatSubunitLength"]
        end = loc["end"]
        unit = reference.get_sequence("ga4gh:" + reference.accession, end - size, end)
        # The first nonzero rotation equal to the original is its smallest period.
        state["repeatSubunitLength"] = (unit + unit).find(unit, 1)
    return result


def vrs_allele(
    variant: dict[str, str], genome: str, contig: str, start: int,
    reference: FastaReference | None,
) -> dict[str, Any]:
    ref, alt = variant["REF"].upper(), variant["ALT"].upper()
    if not re.fullmatch("[ACGTN]+", ref) or not re.fullmatch("[ACGTN]+", alt):
        raise ValueError(f"VRS requires literal sequence alleles, got {ref}>{alt}")
    if reference is not None:
        accession, length = reference.select(variant["CHROM"])
    else:
        entry = _assembly_sequences()[genome].get(contig)
        if not entry:
            raise ValueError(
                f"No offline refget accession for {genome} contig {contig!r}; "
                "use annotation with its matching FASTA or --variation-format legacy"
            )
        accession, length = entry
    end = start + len(ref)
    if start < 0 or end > length:
        raise ValueError(f"REF interval outside {contig} (length {length})")
    if reference and reference.get_sequence("ga4gh:" + accession, start, end) != ref:
        raise ValueError(f"VCF REF {ref} does not match the FASTA")

    # SNVs are already unambiguous. For offline indels remove VCF padding,
    # but do not attempt fully justified normalization without flanking bases.
    snv = len(ref) == len(alt) == 1 and ref != alt
    if not reference and not snv and ref != alt:
        limit = min(len(ref), len(alt))
        suffix = prefix = 0
        while suffix < limit and ref[-1 - suffix] == alt[-1 - suffix]:
            suffix += 1
        while prefix < limit - suffix and ref[prefix] == alt[prefix]:
            prefix += 1
        start += prefix
        end -= suffix
        alt = alt[prefix : len(alt) - suffix]
    allele = {
        "type": "Allele",
        "location": {
            "type": "SequenceLocation",
            "sequenceReference": {"type": "SequenceReference", "refgetAccession": accession},
            "start": start,
            "end": end,
        },
        "state": {"type": "LiteralSequenceExpression", "sequence": alt},
    }
    return _normalize(allele, reference) if reference and not snv else allele
