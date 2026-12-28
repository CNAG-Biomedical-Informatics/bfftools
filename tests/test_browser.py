from __future__ import annotations

import gzip
import json
import sqlite3
import tempfile
from contextlib import closing
import unittest
from pathlib import Path
from unittest import mock

import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import bff_tools.browser as browser  # noqa: E402
from bff_tools.browser import (  # noqa: E402
    BrowserError,
    generate_browser_report,
    load_gene_panels,
    variant_to_row,
)


def example_variant(*, gene: str = "BRCA1", impact: str = "HIGH") -> dict:
    return {
        "variantInternalId": "chr17_43071077_A_G",
        "identifiers": {
            "genomicHGVSId": "17:g.43071077A>G",
            "variantAlternativeIds": [
                {"id": "dbSNP:rs123"},
                {"id": "ClinVar:456"},
            ],
        },
        "_position": {"assemblyId": "hg38", "refseqId": "17", "startInteger": 43071076},
        "variantQuality": {"QUAL": 99, "FILTER": "PASS", "DP": 120},
        "variation": {
            "referenceBases": "A",
            "alternateBases": "G",
            "variantType": "SNP",
            "location": {"interval": {"start": {"value": 43071076}}},
        },
        "molecularAttributes": {
            "geneIds": [gene],
            "molecularEffects": [{"label": "missense"}],
            "aminoacidChanges": ["p.Lys1Arg"],
            "annotationImpact": [impact],
        },
        "variantLevelData": {
            "clinicalInterpretations": [
                {
                    "clinicalRelevance": "pathogenic",
                    "effect": {"label": "Hereditary breast cancer"},
                }
            ]
        },
        "caseLevelData": [
            {
                "biosampleId": "sample-1",
                "zygosity": {"label": "1|1"},
                "depth": "42",
            }
        ],
    }


def write_bff(path: Path, variants: list[object], *, jsonl: bool = False) -> None:
    opener = gzip.open if path.suffix == ".gz" else Path.open
    with opener(path, "wt", encoding="utf-8") as handle:
        if jsonl:
            for variant in variants:
                json.dump(variant, handle, separators=(",", ":"))
                handle.write("\n")
            return
        handle.write("[\n")
        for index, variant in enumerate(variants):
            if index:
                handle.write(",\n")
            json.dump(variant, handle, separators=(",", ":"))
        handle.write("\n]\n")


class BrowserTests(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.dest = self.root / "browser"
        self.source = self.root / "records.json.gz"
        self.panels = self.root / "panels"
        self.panels.mkdir()
        (self.panels / "test.lst").write_text("# Test panel\n\nbrca1\nCHEK2\n", encoding="utf-8")

    def build(self, variants: list[dict]) -> dict:
        write_bff(self.source, variants)
        return generate_browser_report(self.source, self.dest, panel_dir=self.panels)

    def database(self):
        return closing(sqlite3.connect(self.dest / "variants.sqlite"))

    def test_all_impacts_gene_panel_union_and_original_alleles(self) -> None:
        (self.panels / "duplicate.lst").write_text("BRCA1\n", encoding="utf-8")
        variant = example_variant(gene="other", impact="LOW")
        attrs = variant["molecularAttributes"]
        attrs["geneIds"].append("BRCA1")
        attrs["molecularEffects"].append({"label": "frameshift_variant"})
        attrs["annotationImpact"].append("HIGH")
        variants = [variant, example_variant(gene="CHEK2-OTHER", impact="MODERATE"),
                    example_variant(impact="MODIFIER"), example_variant(gene="TTN", impact="LOW")]
        for n, record in enumerate(variants):
            record["_position"]["startInteger"] += n
        variants[-1]["_position"]["refseqId"] = "2"
        summary = self.build(variants)
        self.assertEqual(summary["total"], 4)
        self.assertEqual(summary["exampleGene"], "BRCA1")
        self.assertEqual(summary["counts"]["panelReport"], 2)
        self.assertEqual(summary["panels"], {"test": 3, "duplicate": 2})
        self.assertEqual(summary["density"], {"17": [1, 1, 1], "2": [1]})
        with self.database() as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(db.execute("PRAGMA application_id").fetchone()[0], 1111901745)
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT n FROM hits WHERE key='panel-report'").fetchall(),
                             [(1,), (2,)])
            self.assertEqual(db.execute("SELECT n FROM hits WHERE key='g:OTHER'").fetchall(), [(1,)])
            self.assertEqual(db.execute(
                "SELECT pos,ref,alt,gene,impact,consequence FROM sites WHERE n=1"
            ).fetchone(), (43071077, "A", "G", "BRCA1", 4, "frameshift_variant"))
            self.assertEqual(db.execute("SELECT impact FROM sites ORDER BY n").fetchall(),
                             [(4,), (3,), (1,), (2,)])
            self.assertNotIn("DP", [r[1] for r in db.execute("PRAGMA table_info(sites)")])

    def test_payload_and_sample_index_across_blocks_and_sparse_chunks(self) -> None:
        rows = [example_variant() for _ in range(66)]
        for i, record in enumerate(rows):
            record["variantInternalId"] = f"chr17_{i+1}_A_G"
            record["caseLevelData"] = []
        rows[1]["caseLevelData"] = [{"biosampleId": "A", "zygosity": {"label": "0/1"}, "depth": "10"}]
        rows[3]["caseLevelData"] = [{"biosampleId": "A", "zygosity": {"label": "1|1"}}]
        rows[65]["caseLevelData"] = [{"biosampleId": "B", "zygosity": {"label": "1"}}]
        with mock.patch.object(browser, "MASK_WIDTH", 3):
            meta = self.build(rows)
        self.assertEqual((meta["samples"], meta["counts"]["calls"]), (2, 3))
        with self.database() as db:
            masks = {name: gzip.decompress(data) for name, data in db.execute("SELECT * FROM samples")}
            self.assertEqual(masks["A"], bytes([0, 1, 0, 2]) + bytes(62))
            self.assertEqual(masks["B"], bytes(65) + bytes([3]))
            self.assertEqual(db.execute("SELECT hom,het FROM sites WHERE n=4").fetchone(), (1, 0))
            blocks = {idx: gzip.decompress(data).splitlines() for idx, data in db.execute("SELECT * FROM payload")}
            self.assertEqual([len(blocks[i]) for i in sorted(blocks)], [64, 2])
            self.assertEqual([json.loads(blocks[b][s]) for b, s in db.execute(
                "SELECT block,slot FROM sites ORDER BY n")], rows)

    def test_script_safety_and_offline_assets(self) -> None:
        record = example_variant()
        record["_info"] = {"datasetId": "</script><script>alert('unsafe')</script>__MARK__"}
        self.build([record])
        html = (self.dest / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("</script><script>alert", html)
        self.assertIn(r"\u003c/script>", html)
        self.assertIn("connect-src 'none'", html)
        self.assertIn("waSqlite", html)
        self.assertNotIn("sample-1", html)
        self.assertNotIn(record["variantInternalId"], html)
        self.assertNotIn("__WORKER__", html)
        self.assertNotIn("__PREVIEW__", html)
        self.assertNotIn("Uint8Array.fromBase64(", html)
        self.assertIn("variants.sqlite", (self.dest / "README.txt").read_text())
        self.assertEqual(sorted(p.name for p in self.dest.iterdir()), ["README.txt", "index.html", "variants.sqlite"])

    def test_legacy_and_vrs_classifications_and_external_ids(self) -> None:
        old = example_variant()
        old["identifiers"]["clinvarVariantId"] = "clinvar:456,456"
        old["identifiers"]["variantAlternativeIds"].append({"id": "ClinVar:456,123"})
        old["frequencyInPopulations"] = [
            {"source": "gnomAD", "frequencies": [{"alleleFrequency": 0.02}, {"alleleFrequency": 0.1}]},
            {"source": "ExAC", "frequencies": [{"alleleFrequency": 0.9}]},
        ]
        combined = example_variant()
        combined["variantLevelData"]["clinicalInterpretations"][0]["_CLINVAR_CLNSIG"] = "Likely_pathogenic/Pathogenic"
        conflict = example_variant()
        conflict["variantLevelData"] = {"_CLINVAR_CLNSIG": "Conflicting_interpretations_of_pathogenicity"}
        self.build([old, combined, conflict])
        with self.database() as db:
            self.assertEqual(db.execute("SELECT cv,rs,af FROM sites WHERE n=1").fetchone(),
                             ("123, 456", "rs123", 0.1))
            self.assertEqual(db.execute("SELECT key,n FROM hits WHERE key LIKE 's:%' ORDER BY n").fetchall(),
                             [("s:pathogenic", 1), ("s:pathogenic/likely pathogenic", 2), ("s:conflicting", 3)])
            self.assertEqual(db.execute("SELECT af FROM sites WHERE n=2").fetchone(), (None,))

    def test_jsonl_gz_and_missing_annotations(self) -> None:
        record = example_variant()
        record["_position"].update(referenceBases="A", alternateBases="G", variantType="SNP")
        record["variation"] = {"type": "Allele", "location": {"start": 10, "end": 11}}
        for name in ("identifiers", "caseLevelData", "variantQuality", "molecularAttributes"):
            del record[name]
        for suffix in (".jsonl", ".jsonl.gz"):
            source = self.root / ("bff" + suffix)
            write_bff(source, [record], jsonl=True)
            out = self.root / ("out" + suffix)
            summary = generate_browser_report(source, out, panel_dir=self.panels)
            self.assertEqual((summary["format"], summary["samples"]), ("VRS", 0))
            self.assertEqual(variant_to_row(record)["impact"], 0)

    def test_invalid_records_are_not_published(self) -> None:
        other = example_variant()
        other["_position"]["assemblyId"] = "hg19"
        negative = example_variant()
        negative["_position"]["startInteger"] = -1
        for invalid in [other, negative, {}, 12, {"_position": []}]:
            with self.subTest(invalid=invalid), self.assertRaisesRegex(BrowserError, "record 2"):
                self.build([example_variant(), invalid])
            self.assertFalse(self.dest.exists())
        self.source.write_bytes(b"not gzip")
        with self.assertRaisesRegex(BrowserError, "Cannot build browser"):
            generate_browser_report(self.source, self.dest)
        self.assertFalse(self.dest.exists())

    def test_panel_file_diagnostics_and_overwrite_guard(self) -> None:
        with self.assertRaisesRegex(BrowserError, "does not exist"):
            load_gene_panels(self.root / "missing")
        with self.assertRaisesRegex(BrowserError, "No .lst"):
            load_gene_panels(self.root)
        for text, error in [("# comment", "Empty gene panel"), ("A\tB", "one gene symbol")]:
            (self.panels / "test.lst").write_text(text)
            with self.assertRaisesRegex(BrowserError, error):
                self.build([])
        self.dest.mkdir()
        (self.dest / "keep").touch()
        with self.assertRaisesRegex(BrowserError, "already exists"):
            self.build([])
        self.assertTrue((self.dest / "keep").is_file())
        with mock.patch.dict(sys.modules, {"sqlite3": None}), self.assertRaisesRegex(BrowserError, "sqlite3"):
            self.build([])


if __name__ == "__main__":
    unittest.main()
