"""Build the offline HTML viewer and its read-only SQLite index in one pass."""
from __future__ import annotations

import base64
import json
import re
import tempfile
from collections import Counter
from contextlib import closing
from pathlib import Path
from typing import Any, Iterable

try:
    from isal import igzip as gzip
except ImportError:  # pragma: no cover - source checkout without the optional accelerator
    import gzip

from .parity import ParityError, iter_streamed_bff
from .vcf2bff import json_record_encoder

PANEL_DIR = Path(__file__).with_name("panels")
ASSETS = Path(__file__).with_name("browser_assets")
REPORT_ASSETS = tuple(ASSETS / file for file in (
    "report.html", "report.css", "report.js", "reader.js", "mark.png",
    "vendor/tabulator-6.5.0.min.css", "vendor/tabulator-6.5.0.min.js",
    "vendor/wa-sqlite.min.js", "vendor/lucide.svg", "vendor/NOTICE.txt",
))

# Keep record payloads separate from the small rows used for sorting and paging.
SCHEMA = """
PRAGMA page_size=8192;
PRAGMA journal_mode=OFF;
PRAGMA synchronous=OFF;
PRAGMA temp_store=FILE;
PRAGMA cache_size=-32768;
PRAGMA application_id=1111901745;
PRAGMA user_version=1;
CREATE TABLE meta(info TEXT);
CREATE TABLE sites(
    n INTEGER PRIMARY KEY, chr TEXT, pos INTEGER, vid TEXT, gene TEXT, impact INTEGER,
    consequence TEXT, kind TEXT, sig TEXT, cv TEXT, rs TEXT, carriers INTEGER,
    hom INTEGER, het INTEGER, qual REAL, filter TEXT, af REAL, block INTEGER, slot INTEGER,
    ref TEXT, alt TEXT
);
CREATE TABLE hits(key TEXT, n INTEGER, PRIMARY KEY(key,n)) WITHOUT ROWID;
CREATE TABLE payload(block INTEGER PRIMARY KEY, body BLOB);
CREATE TABLE samples(name TEXT PRIMARY KEY, mask BLOB);
"""
GT = {"0/1": 1, "1/0": 1, "0|1": 1, "1|0": 1, "1/1": 2, "1|1": 2}
SEVERITY = {"HIGH": 4, "MODERATE": 3, "LOW": 2, "MODIFIER": 1}
MASK_WIDTH = 8192


class BrowserError(RuntimeError):
    pass


def load_gene_panels(panel_dir: Path) -> dict[str, set[str]]:
    if not panel_dir.is_dir():
        raise BrowserError(f"Gene panel directory does not exist: <{panel_dir}>")
    panels = {}
    for path in sorted(panel_dir.glob("*.lst")):
        genes = set()
        for i, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
            symbol = line.strip()
            if not symbol or symbol.startswith("#"):
                continue
            if re.search(r"[,;/|\s]", symbol):
                raise BrowserError(f"Expected one gene symbol per line in {path} at line {i}")
            genes.add(symbol.upper())
        if not genes:
            raise BrowserError(f"Empty gene panel: {path}")
        panels[path.stem] = genes
    if not panels:
        raise BrowserError(f"No .lst gene panels found in <{panel_dir}>")
    return panels


def _gene_candidates(values: Iterable[str]) -> set[str]:
    # Preserve the report's panel matching for SnpEff intergenic names (A-B).
    candidates = set()
    for value in values:
        for token in re.split(r"[,;/|\s]+", value.upper()):
            if token and token != ".":
                candidates.add(token)
                candidates.update(part for part in token.split("-") if part)
    return candidates


def _external_ids(identifiers: dict, prefix: str) -> list[str]:
    values = [item["id"] for item in identifiers.get("variantAlternativeIds", [])
              if item.get("id", "").startswith(prefix + ":")]
    if prefix == "ClinVar" and identifiers.get("clinvarVariantId"):
        values.append(identifiers["clinvarVariantId"])
    # Old BFFs can contain repeated or comma-separated ClinVar IDs.
    return sorted({part.strip() for value in values for part in value.split(":")[-1].split(",")
                   if part.strip() not in ("", ".")})


def _classifications(level: dict) -> list[str]:
    # Never split an aggregate ClinVar label into independent assertions.
    labels = set()
    for item in [level, *level.get("clinicalInterpretations", [])]:
        label = item.get("_CLINVAR_CLNSIG") or item.get("clinicalRelevance")
        if label:
            labels.add(label.lower().replace("_", " "))
    return sorted(labels)


def variant_to_row(variant: dict[str, Any]) -> dict[str, Any]:
    position = variant["_position"]
    variation = variant["variation"]
    is_vrs = variation.get("type") == "Allele"
    # Normalized VRS repeats can extend beyond the original VCF anchor.
    source = position if is_vrs else variation
    chrom = position["refseqId"]
    start = position["startInteger"]
    if not chrom or not position["assemblyId"] or type(start) is not int or start < 0:
        raise ValueError("Invalid _position: expected assemblyId, refseqId and a zero-based startInteger")
    attrs = variant.get("molecularAttributes", {})
    genes = attrs.get("geneIds", [])
    impacts = [SEVERITY.get(x, 0) for x in attrs.get("annotationImpact", [])]
    effects = attrs.get("molecularEffects", [])
    top = impacts.index(max(impacts)) if impacts else 0
    identifiers = variant.get("identifiers", {})
    return {
        "id": variant["variantInternalId"], "assembly": position["assemblyId"],
        "chr": str(chrom), "position": start, "format": "VRS" if is_vrs else "Legacy",
        "referenceBases": source.get("referenceBases"), "alternateBases": source.get("alternateBases"),
        "variantType": source.get("variantType", ""),
        "gene": genes[top] if top < len(genes) else "",
        "genes": {gene.upper() for gene in genes if gene and gene != "."},
        "impact": impacts[top] if impacts else 0,
        "effect": effects[top].get("label", "") if top < len(effects) else "",
        "clinvar": _external_ids(identifiers, "ClinVar"),
        "dbsnp": _external_ids(identifiers, "dbSNP"),
        "clinical": _classifications(variant.get("variantLevelData", {})),
    }


def _gnomad_max(variant: dict) -> float | None:
    return max((
        f["alleleFrequency"] for db in variant.get("frequencyInPopulations", [])
        if "gnomad" in db.get("source", "").lower() for f in db.get("frequencies", [])
        if isinstance(f.get("alleleFrequency"), (int, float))
    ), default=None)


def _add_density(db, meta: dict) -> None:
    meta["density"] = {}
    for chrom, (lo, hi, _) in meta["contigs"].items():
        counts = [0] * min(128, hi - lo + 1)
        for i, count in db.execute(
            "SELECT ((pos-?) * ?) / ? AS bucket, count(*) FROM sites WHERE chr=? GROUP BY bucket",
            (lo, len(counts), hi - lo + 1, chrom)
        ):
            counts[i] = count
        meta["density"][chrom] = counts


class _SampleIndex:
    """Transpose calls into one compressed, independently readable mask per sample."""

    def __init__(self, db, staging: Path):
        db.execute("ATTACH ? AS staging", (str(staging),))
        db.executescript("""
            PRAGMA staging.synchronous=OFF;
            PRAGMA staging.journal_mode=OFF;
            PRAGMA staging.cache_size=-8192;
            CREATE TABLE staging.chunks(name TEXT, start INTEGER, body BLOB);
        """)
        self.db = db
        self.masks: dict[str, bytearray] = {}
        self.start = 0

    def add(self, n: int, calls: list[dict]) -> tuple[int, int]:
        # A byte per position: 0 absent, 1 heterozygous, 2 homozygous ALT, 3 other.
        # Spool to disk in chunks, not an in-memory sample x chromosome matrix.
        i = n - 1 - self.start
        hom = het = 0
        for call in calls:
            name = call.get("biosampleId")
            gt = GT.get(call.get("zygosity", {}).get("label"), 3)
            hom += gt == 2
            het += gt == 1
            if name:
                if name not in self.masks:
                    self.masks[name] = bytearray(MASK_WIDTH)
                self.masks[name][i] = gt
        if i + 1 == MASK_WIDTH:
            self.flush(n)
        return hom, het

    def flush(self, n: int) -> None:
        self.db.executemany("INSERT INTO staging.chunks VALUES (?,?,?)", (
            (name, self.start, gzip.compress(mask[:n - self.start], mtime=0))
            for name, mask in self.masks.items()
        ))
        self.masks.clear()
        self.start = n

    def finish(self, n: int) -> int:
        self.flush(n)
        self.db.execute("CREATE INDEX staging.by_name ON chunks(name,start)")
        names = self.db.execute("SELECT DISTINCT name FROM staging.chunks")
        count = 0
        for (name,) in names:
            mask = bytearray(n)
            for start, part in self.db.execute(
                "SELECT start, body FROM staging.chunks WHERE name=?", (name,)
            ):
                unpacked = gzip.decompress(part)
                mask[start:start + len(unpacked)] = unpacked
            self.db.execute("INSERT INTO samples VALUES (?,?)", (name, gzip.compress(mask, mtime=0)))
            count += 1
        return count


def _index_keys(row: dict, panels: dict, counts: Counter, panel_counts: Counter) -> set[str]:
    keys = {"g:" + name for name in row["genes"]}
    keys.update("c:" + item for item in row["clinvar"])
    keys.update("r:" + item.lower() for item in row["dbsnp"])
    for label in row["clinical"]:
        if label.startswith("conflicting "):
            label = "conflicting"
        elif label in ("likely pathogenic/pathogenic", "likely benign/benign"):
            label = "/".join(reversed(label.split("/")))
        keys.add("s:" + label)
    candidates = _gene_candidates(row["genes"])
    matched = False
    for name, panel in panels.items():
        if not candidates.isdisjoint(panel):
            keys.add("p:" + name)
            panel_counts[name] += 1
            matched = True
    if row["impact"] >= 3 and matched:
        keys.add("panel-report")
        counts["panelReport"] += 1
    return keys


def _build_index(db, source: Path, staging: Path, panels: dict, verbose: bool) -> dict:
    db.executescript(SCHEMA)
    samples = _SampleIndex(db, staging)
    counts, panel_counts = Counter(), Counter()
    contigs: dict[str, list[int]] = {}
    meta: dict[str, Any] = {"assembly": "", "format": "", "dataset": "", "source": source.name}
    encode = json_record_encoder()
    data = bytearray()
    block = slot = n = 0

    def flush() -> None:
        nonlocal block, slot
        db.execute("INSERT INTO payload VALUES (?,?)", (block, gzip.compress(bytes(data), mtime=0)))
        data.clear()
        slot = 0
        block += 1

    for n, variant in enumerate(iter_streamed_bff(source), 1):
        try:
            row = variant_to_row(variant)
            if n == 1:
                meta.update(assembly=row["assembly"], format=row["format"],
                            dataset=variant.get("_info", {}).get("datasetId", ""))
            elif row["assembly"] != meta["assembly"] or row["format"] != meta["format"]:
                raise ValueError("Mixed assemblies or variation formats")
            coord = row["position"] + 1
            chrom = row["chr"]
            region = contigs.setdefault(chrom, [coord, coord, 0])
            region[0], region[1] = min(region[0], coord), max(region[1], coord)
            region[2] += 1
            keys = _index_keys(row, panels, counts, panel_counts)
            db.executemany("INSERT INTO hits VALUES (?,?)", ((key, n) for key in keys))
            calls = variant.get("caseLevelData", [])
            hom, het = samples.add(n, calls)
            counts["clinvar"] += bool(row["clinvar"])
            counts["high"] += row["impact"] == 4
            counts["calls"] += len(calls)

            # Fetching one detail decompresses at most 64 small records, or one
            # large record. Paging and filtering never touch the JSON blocks.
            raw = encode(variant)
            if slot and (slot == 64 or len(data) + len(raw) > (1 << 20)):
                flush()
            quality = variant.get("variantQuality", {})
            db.execute("INSERT INTO sites VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                n, chrom, coord, row["id"], row["gene"], row["impact"], row["effect"],
                row["variantType"], ", ".join(row["clinical"]), ", ".join(row["clinvar"]),
                ", ".join(row["dbsnp"]), len(calls), hom, het, quality.get("QUAL"),
                quality.get("FILTER"), _gnomad_max(variant), block, slot,
                row["referenceBases"], row["alternateBases"],
            ))
            data.extend(raw)
            data.append(10)
            slot += 1
        except (KeyError, TypeError, AttributeError, ValueError, OverflowError) as exc:
            raise BrowserError(f"Invalid BFFtools genomic variation at record {n}: {exc}") from exc
        if verbose and not n % 10_000:
            print(f"Indexed {n:,} variants and {counts['calls']:,} calls", flush=True)

    if slot:
        flush()
    if verbose:
        print(f"Building filters for {n:,} variants", flush=True)
    db.executescript("""
        CREATE INDEX locus ON sites(chr,pos);
        CREATE INDEX by_impact ON sites(impact);
        CREATE INDEX by_gene ON sites(gene);
        CREATE INDEX by_carriers ON sites(carriers);
        CREATE INDEX by_qual ON sites(qual);
        CREATE INDEX by_type ON sites(kind);
        CREATE INDEX clinvar ON sites(n) WHERE cv<>'';
        CREATE INDEX called_hom ON sites(n) WHERE hom>0;
        CREATE INDEX called_het ON sites(n) WHERE het>0;
        CREATE INDEX pass ON sites(n) WHERE filter='PASS';
        CREATE INDEX freq ON sites(af);
    """)
    meta.update(total=n, samples=samples.finish(n), counts=counts, contigs=contigs,
                panels={name: panel_counts[name] for name in panels})
    # The search example should be a real hit, even for a single-gene file.
    example = db.execute(
        "SELECT gene FROM sites WHERE impact>=3 AND gene NOT IN ('', '.') ORDER BY impact DESC LIMIT 1"
    ).fetchone()
    if example:
        meta["exampleGene"] = example[0]
    _add_density(db, meta)
    db.execute("INSERT INTO meta VALUES (?)", (json.dumps(meta),))
    db.commit()
    return meta


def _render(preview: dict) -> str:
    def read(name: str) -> str:
        return (ASSETS / name).read_text(encoding="utf-8")

    def for_script(value: Any) -> str:
        return json.dumps(value).replace("<", "\\u003c")

    html = read("report.html").replace("/* APP */", read("report.js"))
    html = re.sub(
        r"\[\[([a-z0-9-]+)\]\]",
        r"<svg class='icon' aria-hidden='true'><use href='#icon-\1'></use></svg>",
        html,
    )
    worker = read("vendor/wa-sqlite.min.js") + "\n" + read("reader.js")
    return (
        html.replace("/* TABLE_STYLE */", read("vendor/tabulator-6.5.0.min.css"))
        .replace("/* STYLE */", read("report.css"))
        .replace("/* TABLE */", read("vendor/tabulator-6.5.0.min.js").replace("</script", "<\\/script"))
        .replace("<!-- ICONS -->", read("vendor/lucide.svg"))
        .replace("__MARK__", base64.b64encode((ASSETS / "mark.png").read_bytes()).decode())
        .replace("<!-- LICENSES -->", "<!--\n" + read("vendor/NOTICE.txt").replace("--", "- -") + "-->")
        .replace("__WORKER__", for_script(worker))
        .replace("__PREVIEW__", for_script(preview))
    )


def generate_browser_report(
    source: Path, destination: Path, *, panel_dir: Path = PANEL_DIR, verbose: bool = False
) -> dict[str, Any]:
    """Publish a complete folder together, never a partial database or stale HTML."""
    try:
        import sqlite3
    except ImportError as exc:
        raise BrowserError("The browser requires a Python installation with sqlite3.") from exc

    if destination.exists():
        raise BrowserError(f"Browser output already exists: {destination}. Choose a new directory.")
    try:
        panels = load_gene_panels(panel_dir)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
            report = Path(tmp) / "browser"
            report.mkdir()
            database = report / "variants.sqlite"
            with closing(sqlite3.connect(database)) as db:
                meta = _build_index(db, source, Path(tmp) / "staging.sqlite", panels, verbose)
            preview = dict(meta, filename=database.name, size=database.stat().st_size)
            (report / "index.html").write_text(_render(preview), encoding="utf-8")
            (report / "README.txt").write_text(
                "BFFtools Browser\n================\n\n"
                "Open index.html in a modern web browser. Choose Open database at the top\n"
                "right and select variants.sqlite, or drag that file onto the page.\n"
                "No web server or installation is required. Keep these files together.\n\n"
                f"Source: {source.name}\nVariants: {meta['total']:,}\n"
                f"Biosample IDs: {meta['samples']:,}\n\n"
                "Search by gene symbol, rsID, ClinVar ID, variant ID or region (1-based).\n"
                "Panel report selects HIGH and MODERATE matches in the indexed panels.\n"
                "Select a row for annotations, sample calls and the full BFF record.\n\n"
                "For research use only. The HTML contains a summary. The database and\n"
                "JSON downloads include full records, even with filters applied. Protect\n"
                "them like the input data. External links contact the selected website.\n",
                encoding="utf-8",
            )
            report.rename(destination)
        return meta
    except (OSError, EOFError, ParityError, sqlite3.Error, UnicodeError) as exc:
        raise BrowserError(f"Cannot build browser from {source}: {exc}") from exc
