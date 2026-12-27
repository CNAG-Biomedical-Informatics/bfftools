from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import bff_tools.validator as validator  # noqa: E402
from bff_tools.validator import ValidatorError  # noqa: E402


class SchemaRegistryTests(unittest.TestCase):
    def test_v230_snapshot_is_self_contained_and_is_the_default(self) -> None:
        schema_dir = validator.packaged_schema_dir("2.3.0")
        self.assertEqual(schema_dir, validator.packaged_schema_dir("v2.3.0"))
        self.assertEqual(validator.default_schema_dir(), schema_dir)
        manifest = json.loads((schema_dir / "manifest.json").read_bytes())
        self.assertEqual(manifest["schemaVersion"], schema_dir.name)
        self.assertEqual(set(manifest["collections"]), set(validator.COLLECTIONS))
        validator.validate_schemas(schema_dir=schema_dir, announce=False)
        for collection, metadata in manifest["collections"].items():
            with self.subTest(collection=collection):
                payload = (schema_dir / metadata["path"]).read_bytes()
                self.assertEqual(hashlib.sha256(payload).hexdigest(), metadata["sha256"])
                if collection != "genomicVariations":
                    self.assertNotIn(b'"$ref"', payload)
                    continue
                # The only retained reference is local, for recursive GKM extensions.
                self.assertNotIn(b'"$ref"', payload.replace(b'"$ref": "#/$defs/Extension"', b""))
                schema = json.loads(payload)
                extension = validator._schema_validator({
                    "$schema": schema["$schema"], "$defs": schema["$defs"], "$ref": "#/$defs/Extension"
                })
                nested = {"name": "outer", "value": 1, "extensions": [{"name": "inner", "value": 2}]}
                self.assertTrue(extension.is_valid(nested))
                del nested["extensions"][0]["value"]
                self.assertFalse(extension.is_valid(nested))

    def test_version_selection_rejects_unknown_versions_and_paths(self) -> None:
        for version in ("", "2.1.0", "v2.3", "../v2.3.0", "2.3.0/.."):
            with self.subTest(version=version), self.assertRaisesRegex(ValidatorError, "2.0.0, 2.3.0"):
                validator.packaged_schema_dir(version)

    def test_v230_accepts_existing_vrs_1x_allele_and_copy_number_change(self) -> None:
        # VRS 1.x inputs use sequence_id/interval and copy_change, unlike VRS 2.x.
        allele = {
            "type": "Allele",
            "location": {
                "type": "SequenceLocation",
                "sequence_id": "ga4gh:SQ.XOgHwwR3Upfp5sZYk6ZKzvV25a4RBVu8",
                "interval": {
                    "type": "SequenceInterval",
                    "start": {"type": "Number", "value": 10},
                    "end": {"type": "Number", "value": 11},
                },
            },
            "state": {"type": "LiteralSequenceExpression", "sequence": "T"},
        }
        copy_number = {
            "type": "CopyNumberChange",
            "subject": {"type": "Gene", "gene_id": "hgnc:1100"},
            "copy_change": "efo:0030070",
        }
        records = [
            {"variantInternalId": "v1", "variation": allele},
            {"variantInternalId": "v2", "variation": copy_number},
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "genomicVariations.json"
            path.write_text(json.dumps(records), encoding="utf-8")
            result = validator.validate_inputs([path], include_genomic=True)
            self.assertTrue(result.ok, result.issues)
            self.assertEqual(result.checked, 2)

            del allele["location"]["interval"]["end"]
            copy_number["copy_change"] = "invalid"
            path.write_text(json.dumps(records), encoding="utf-8")
            result = validator.validate_inputs([path], include_genomic=True)
            self.assertEqual([issue.row for issue in result.issues], [1, 2])

    def test_v200_schema_manifest_matches_complete_dereferenced_set(self) -> None:
        schema_dir = validator.packaged_schema_dir("2.0.0")
        manifest = json.loads(
            (schema_dir / "manifest.json").read_text(encoding="utf-8")
        )

        self.assertEqual(schema_dir.name, "v2.0.0")
        self.assertEqual(manifest["schemaVersion"], schema_dir.name)
        self.assertIs(manifest["dereferenced"], True)
        self.assertEqual(set(manifest["collections"]), set(validator.COLLECTIONS))

        for collection, metadata in manifest["collections"].items():
            with self.subTest(collection=collection):
                path = schema_dir / metadata["path"]
                payload = path.read_bytes()
                self.assertEqual(hashlib.sha256(payload).hexdigest(), metadata["sha256"])
                self.assertNotIn(b'"$ref"', payload)
                validator._schema_validator(
                    json.loads(payload),
                    check_schema=True,
                    schema_path=path,
                )

    def test_current_schema_pointer_reports_missing_invalid_and_unknown_versions(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            with mock.patch.object(validator, "SCHEMA_ROOT", root):
                with self.assertRaisesRegex(ValidatorError, "Cannot read"):
                    validator.current_schema_version()

                (root / "CURRENT").write_text("../outside\n", encoding="utf-8")
                with self.assertRaisesRegex(ValidatorError, "Invalid current"):
                    validator.current_schema_version()

                (root / "CURRENT").write_text("v9.9.9\n", encoding="utf-8")
                with self.assertRaisesRegex(ValidatorError, "does not exist"):
                    validator.default_schema_dir()

    def test_cineca_current_mirror_matches_schema_and_snapshot_checksums(self) -> None:
        root = ROOT / "CINECA_synthetic_cohort_EUROPE_UK1"
        current = root / "current"
        snapshot = root / "versions" / validator.current_schema_version()

        self.assertTrue(current.is_dir())
        self.assertFalse(current.is_symlink())
        self.assertTrue((root / "Beacon-v2-Models_CINECA_UK1.xlsx").is_symlink())
        self.assertTrue((root / "bff").is_symlink())
        self.assertEqual(
            (root / "Beacon-v2-Models_CINECA_UK1.xlsx").resolve(),
            (current / "Beacon-v2-Models_CINECA_UK1.xlsx").resolve(),
        )
        self.assertEqual((root / "bff").resolve(), (current / "bff").resolve())

        self.assertEqual(
            (current / "manifest.json").read_bytes(),
            (snapshot / "manifest.json").read_bytes(),
        )

        for version in ("v2.0.0", "v2.3.0"):
            directory = root / "versions" / version
            manifest = json.loads((directory / "manifest.json").read_bytes())
            self.assertEqual(manifest["schemaVersion"], version)
            self.assertEqual(set(manifest["bffCollections"]), set(validator.METADATA_COLLECTIONS))
            artifacts = [manifest["workbook"], *manifest["bffCollections"].values()]
            for metadata in artifacts:
                with self.subTest(version=version, path=metadata["path"]):
                    payload = (directory / metadata["path"]).read_bytes()
                    self.assertEqual(hashlib.sha256(payload).hexdigest(), metadata["sha256"])
                    if directory == snapshot:
                        self.assertEqual((current / metadata["path"]).read_bytes(), payload)


if __name__ == "__main__":
    unittest.main()
