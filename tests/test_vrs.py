from __future__ import annotations

import gzip
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

import pysam
from ga4gh.core import sha512t24u

from test_vcf2bff_mapping import ROOT, snpeff_annotation, write_vcf
from bff_tools.browser import variant_to_row
from bff_tools.config import ConfigError, read_param_file
from bff_tools.vcf2bff import ConversionError, map_record
from bff_tools.vrs_allele import FastaReference


def record(ref, alt, *, chrom="22", pos=1, genome="hs37", reference=None):
    return map_record(
        {"CHROM": chrom, "POS": str(pos), "REF": ref, "ALT": alt, "QUAL": ".", "FILTER": "."},
        {"VT": "SNP" if len(ref) == len(alt) == 1 else "INDEL"},
        {}, [], genome=genome, dataset_id="test", provenance={}, annotated_with={},
        reference=reference,
    )


class VrsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def fasta(self):
        path = self.root / "test reference.fa"
        path.write_text(">22\nCAAAAG\n>X\nC" + "GT" * 30 + "A\n")
        pysam.faidx(str(path))
        return path

    def test_literal_alleles_without_fasta(self):
        for ref, alt, start, end, sequence in [
            ("A", "G", 0, 1, "G"), ("AT", "GC", 0, 2, "GC"),
            ("A", "AT", 1, 1, "T"), ("AT", "A", 1, 2, ""),
            ("CA", "A", 0, 1, ""), ("ACGT", "ATGGT", 1, 2, "TG"),
        ]:
            with self.subTest(ref=ref, alt=alt):
                var = record(ref, alt, chrom="chr22")["variation"]
                self.assertEqual(var, {
                    "type": "Allele",
                    "location": {
                        "type": "SequenceLocation", "start": start, "end": end,
                        "sequenceReference": {
                            "type": "SequenceReference",
                            "refgetAccession": "SQ.XOgHwwR3Upfp5sZYk6ZKzvV25a4RBVu8",
                        },
                    },
                    "state": {"type": "LiteralSequenceExpression", "sequence": sequence},
                })

    def test_assembly_specific_refget_and_unsupported_input(self):
        for genome, contig, expected in [
            ("hg38", "1", "SQ.2YnepKM7OkBoOrKmvHbGqguVfF9amCST"),
            ("hs37", "MT", "SQ.k3grVkjY-hoWcCUojHw6VU6GE3MZ8Sct"),
            ("hg19", "chrM", "SQ.0OuoW5TtYDY1wRpMuLRWJbm53fqreyy5"),
        ]:
            loc = record("C", "T", genome=genome, chrom=contig)["variation"]["location"]
            self.assertEqual(loc["sequenceReference"]["refgetAccession"], expected)
        for alt in ["*", ".", "A]2:34]"]:
            with self.assertRaisesRegex(ConversionError, "literal sequence"):
                record("A", alt)
        with self.assertRaisesRegex(ConversionError, "refget accession"):
            record("A", "C", chrom="chrUn")
        with self.assertRaisesRegex(ConversionError, "outside"):
            record("A", "C", pos=0)

    def test_reference_normalization_and_original_browser_allele(self):
        with closing(FastaReference(self.fasta())) as fa:
            insertion = record("C", "CAA", reference=fa)
            var = insertion["variation"]
            loc = var["location"]
            self.assertEqual((loc["start"], loc["end"]), (1, 5))
            self.assertEqual(loc["sequenceReference"]["refgetAccession"], "SQ." + sha512t24u(b"CAAAAG"))
            self.assertEqual(var["state"], {
                "type": "ReferenceLengthExpression", "length": 6,
                "sequence": "AAAAAA", "repeatSubunitLength": 1,
            })
            row = variant_to_row(insertion)
            self.assertEqual((row["position"], row["referenceBases"], row["alternateBases"],
                              row["variantType"]), (0, "C", "CAA", "INDEL"))
            # Deletions keep the seed length, not the insertion-specific minimum.
            deletion = record("CAA", "C", reference=fa)["variation"]
            self.assertEqual(deletion["state"]["repeatSubunitLength"], 2)
            long_repeat = record("C", "CGTGT", chrom="X", reference=fa)["variation"]
            self.assertEqual(long_repeat["state"]["repeatSubunitLength"], 2)
            self.assertNotIn("sequence", long_repeat["state"])
            snv = record("C", "T", reference=fa)["variation"]
            self.assertEqual(snv["state"]["sequence"], "T")
            with self.assertRaisesRegex(ConversionError, "does not match"):
                record("G", "A", reference=fa)
            with self.assertRaisesRegex(ConversionError, "not in the reference"):
                record("A", "T", chrom="1", reference=fa)
            with self.assertRaises(KeyError):
                fa.get_metadata("wrong")
            with self.assertRaises(KeyError):
                fa.get_sequence("wrong", 0, 1)
        with self.assertRaisesRegex(ValueError, "Missing FASTA index"):
            FastaReference(self.root / "no.fa")

    def test_yaml_precedence_and_reference_checks(self):
        params = self.root / "parameters.yaml"
        args = {"paramfile": str(params), "mode": "vcf"}
        params.write_text("variation_format: legacy\n")
        self.assertEqual(read_param_file(args)["variation_format"], "legacy")
        self.assertEqual(read_param_file(dict(args, variation_format="vrs"))["variation_format"], "vrs")
        params.write_text("variation_format: other\n")
        with self.assertRaisesRegex(ConfigError, "variation_format"):
            read_param_file(args)
        for extra in ({}, {"annotate": False, "variation_format": "legacy"}, {"annotate": False}):
            with self.assertRaises(ConfigError):
                read_param_file({"mode": "vcf", "reference": "missing.fa", **extra})

    def test_preannotated_fasta_and_default_validation_via_alias(self):
        path = write_vcf(self.root, [
            f"22\t1\t.\tC\tCAA\t.\tPASS\tANN={snpeff_annotation('CAA')}\tGT\t0/1\t0/0"
        ])
        project = self.root / "out"
        subprocess.run([
            sys.executable, ROOT / "bin/bff-tools", "vcf", "-i", path, "--no-annotate",
            "--genome", "b37", "--reference", self.fasta(), "--jsonl", "-o", project,
        ], check=True, capture_output=True)
        output = project / "vcf/genomicVariationsVcf.jsonl.gz"
        with gzip.open(output, "rt") as stream:
            item = json.loads(stream.readline())
        self.assertEqual(item["_position"]["assemblyId"], "hs37")
        self.assertEqual(item["variation"]["state"]["repeatSubunitLength"], 1)
        cmd = [sys.executable, ROOT / "bin/bfftools", "validate", "--gv-vcf", "-i", output]
        result = subprocess.run(cmd, check=True, text=True, capture_output=True)
        self.assertIn("Beacon schema: v2.3.0", result.stdout)
        result = subprocess.run(cmd + ["--schema-version", "2.0.0"], text=True, capture_output=True)
        self.assertIn("Beacon schema: v2.0.0", result.stdout)
        self.assertEqual(result.returncode, 1)
