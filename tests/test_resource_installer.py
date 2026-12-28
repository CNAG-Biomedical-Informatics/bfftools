from __future__ import annotations

import contextlib
import hashlib
import io
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from bff_tools import cli  # noqa: E402
from bff_tools import resource_installer as installer  # noqa: E402
from bff_tools.config import DATA_ROOT_ENV  # noqa: E402


class ResourceInstallerTests(unittest.TestCase):
    def test_r3_bundle_definition_is_complete(self) -> None:
        self.assertEqual(installer.BUNDLE_REVISION, "r3")
        self.assertEqual(installer.BUNDLE_NAME, "bfftools-data-r3.tar.gz")
        self.assertEqual(installer.CHECKSUM_NAME, "bfftools-data-r3.tar.gz.sha256")
        self.assertEqual(len(installer.PART_NAMES), 7)
        self.assertEqual(
            set(installer.BUNDLE_FILES),
            {installer.CHECKSUM_NAME, *installer.PART_NAMES},
        )
        self.assertTrue(all(installer.BUNDLE_FILES.values()))

    def test_data_directory_uses_explicit_path_then_environment(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            explicit = Path(tmpdir) / "explicit"
            configured = Path(tmpdir) / "configured"
            with mock.patch.dict(
                "os.environ", {DATA_ROOT_ENV: str(configured)}, clear=False
            ):
                self.assertEqual(
                    installer.resolve_data_directory(str(explicit)),
                    explicit.resolve(),
                )
                self.assertEqual(
                    installer.resolve_data_directory(), configured.resolve()
                )

        with mock.patch.dict("os.environ", {}, clear=True):
            with self.assertRaisesRegex(installer.ResourceInstallError, DATA_ROOT_ENV):
                installer.resolve_data_directory()

    def test_manual_links_include_every_file_and_folder(self) -> None:
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            installer.print_download_links()
        rendered = stdout.getvalue()
        self.assertIn(installer.FOLDER_URL, rendered)
        self.assertIn(installer.MANIFEST_SHA256, rendered)
        for filename, file_id in installer.BUNDLE_FILES.items():
            self.assertIn(filename, rendered)
            self.assertIn(file_id, rendered)

    def test_download_only_fetches_missing_or_empty_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            data_dir = Path(tmpdir)
            (data_dir / "present").write_bytes(b"complete")
            (data_dir / "empty").touch()
            calls = []

            def download(url: str, destination: Path) -> str:
                calls.append((url, destination.name))
                destination.write_bytes(destination.name.encode("ascii"))
                return str(destination)

            with mock.patch.object(
                installer,
                "BUNDLE_FILES",
                {"present": "id-present", "empty": "id-empty", "missing": "id-missing"},
            ), contextlib.redirect_stdout(io.StringIO()):
                for name in installer.BUNDLE_FILES:
                    self.assertEqual(
                        installer.download_if_missing(data_dir, name, downloader=download),
                        data_dir / name,
                    )

            self.assertEqual(
                calls,
                [
                    (installer.google_drive_url("id-empty"), "empty"),
                    (installer.google_drive_url("id-missing"), "missing"),
                ],
            )

            with mock.patch.object(
                installer, "BUNDLE_FILES", {"bad": "id-bad"}
            ), contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaisesRegex(installer.ResourceInstallError, "Download failed"):
                    installer.download_if_missing(
                        data_dir, "bad", downloader=lambda _url, _destination: None
                    )

            with mock.patch("gdown.download", side_effect=RuntimeError("blocked")):
                with self.assertRaisesRegex(installer.ResourceInstallError, "blocked"):
                    installer._gdown_download("https://example.test", data_dir / "part")

            destination = data_dir / "resumable"
            with mock.patch(
                "gdown.download", return_value=str(destination)
            ) as download:
                self.assertEqual(
                    installer._gdown_download("https://example.test", destination),
                    str(destination),
                )
            download.assert_called_once_with(
                "https://example.test",
                str(destination),
                quiet=False,
                resume=True,
            )

    def test_bad_manifest_stops_before_downloading_parts(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir, mock.patch("gdown.download") as download:
            root = Path(tmpdir)
            manifest = root / installer.CHECKSUM_NAME
            with self.assertRaisesRegex(installer.ResourceInstallError, "Cannot read"):
                installer.read_part_checksums(manifest)
            for entry in ("0" * 32, "0" * 64):
                manifest.write_text(f"{entry}  {installer.PART_NAMES[0]}\n", encoding="ascii")
                with contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(
                    installer.ResourceInstallError, "SHA-256 mismatch"
                ):
                    installer.install_resources(root)
            download.assert_not_called()
            self.assertFalse((root / installer.INSTALL_MARKER).exists())

    def test_sha256_split_archive_rejects_corruption_then_installs_offline(self) -> None:
        # Exercise the production tar extraction and all seven part names.
        buffer = io.BytesIO()
        with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
            for folder in installer.EXPECTED_DIRECTORIES:
                member = tarfile.TarInfo(f"{folder}/test")
                member.size = 3
                archive.addfile(member, io.BytesIO(b"abc"))
        payload = buffer.getvalue()
        with tempfile.TemporaryDirectory() as tmpdir, contextlib.redirect_stdout(io.StringIO()):
            root = Path(tmpdir)
            parts = installer.PART_NAMES
            lines = []
            for index, name in enumerate(parts):
                data = payload[index * len(payload) // len(parts):(index + 1) * len(payload) // len(parts)]
                (root / name).write_bytes(data)
                lines.append(f"{hashlib.sha256(data).hexdigest()}  {name}\n")
            manifest = root / installer.CHECKSUM_NAME
            manifest.write_text("".join(lines), encoding="ascii")
            pin = hashlib.sha256(manifest.read_bytes()).hexdigest()
            target = root / installer.BUNDLE_NAME
            target.write_bytes(b"x" * len(payload))
            with mock.patch.object(installer, "MANIFEST_SHA256", pin), mock.patch("gdown.download") as download:
                part = root / parts[1]
                original = part.read_bytes()
                part.write_bytes(b"x" * len(original))
                with self.assertRaisesRegex(installer.ResourceInstallError, "SHA-256 mismatch.*part-01"):
                    installer.install_resources(root)
                self.assertFalse((root / "databases").exists())
                self.assertFalse((root / installer.INSTALL_MARKER).exists())
                self.assertFalse(list(root.glob("*.tmp")))

                part.write_bytes(original)
                self.assertEqual(installer.install_resources(root), root)
                self.assertEqual(target.read_bytes(), payload)
                self.assertEqual((root / "soft/test").read_bytes(), b"abc")
                self.assertEqual((root / installer.INSTALL_MARKER).read_text(), "r3\n")
                self.assertTrue((root / "tmp").is_dir())
                self.assertEqual(installer.install_resources(root), root)
                download.assert_not_called()

    def test_failed_assembly_does_not_overwrite_existing_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir, contextlib.redirect_stdout(io.StringIO()):
            root = Path(tmpdir)
            archive = root / installer.BUNDLE_NAME
            archive.write_bytes(b"existing archive")
            stale = root / f".{installer.BUNDLE_NAME}.tmp"
            stale.symlink_to(archive)
            with self.assertRaisesRegex(installer.ResourceInstallError, "Cannot assemble"):
                installer.assemble_archive(root, {})
            self.assertEqual(archive.read_bytes(), b"existing archive")
            self.assertEqual(list(root.glob("*.tmp")), [stale])

    def test_manifest_must_cover_all_parts(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            manifest = Path(tmpdir) / installer.CHECKSUM_NAME
            manifest.write_text(f"{'0' * 64}  {installer.PART_NAMES[0]}\n", encoding="ascii")
            pin = hashlib.sha256(manifest.read_bytes()).hexdigest()
            with mock.patch.object(installer, "MANIFEST_SHA256", pin):
                with self.assertRaisesRegex(installer.ResourceInstallError, "does not cover"):
                    installer.read_part_checksums(manifest)

    def test_extraction_checks_command_and_layout(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            data_dir = Path(tmpdir)
            archive = data_dir / "bundle.tar.gz"
            archive.touch()

            def successful_run(command, *, check):
                self.assertTrue(check)
                self.assertEqual(command[1:3], ["-xzf", str(archive)])
                (data_dir / "databases").mkdir()
                (data_dir / "soft").mkdir()
                return subprocess.CompletedProcess(command, 0)

            with mock.patch("bff_tools.resource_installer.shutil.which", return_value="/bin/tar"), contextlib.redirect_stdout(io.StringIO()):
                installer.extract_archive(archive, data_dir, run=successful_run)

            empty = data_dir / "empty"
            empty.mkdir()
            with mock.patch("bff_tools.resource_installer.shutil.which", return_value=None), contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaisesRegex(installer.ResourceInstallError, "tar"):
                    installer.extract_archive(archive, empty)

            with mock.patch("bff_tools.resource_installer.shutil.which", return_value="/bin/tar"), contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaisesRegex(installer.ResourceInstallError, "Cannot extract"):
                    installer.extract_archive(
                        archive,
                        empty,
                        run=mock.Mock(side_effect=subprocess.CalledProcessError(2, "tar")),
                    )

    def test_existing_r3_installations_need_no_download(self) -> None:
        for name in (installer.INSTALL_MARKER, ".beacon2-cbi-tools-data-r3.installed"):
            with self.subTest(marker=name), tempfile.TemporaryDirectory() as tmpdir:
                root = Path(tmpdir)
                for folder in installer.EXPECTED_DIRECTORIES:
                    (root / folder).mkdir()
                (root / name).write_text("r3\n", encoding="utf-8")
                with mock.patch.object(installer, "download_if_missing") as download:
                    with contextlib.redirect_stdout(io.StringIO()):
                        self.assertEqual(installer.install_resources(root), root)
                    download.assert_not_called()
                self.assertTrue((root / "tmp").is_dir())
                (root / name).write_text("r2\n", encoding="utf-8")
                with self.assertRaisesRegex(installer.ResourceInstallError, "Unexpected bundle revision"):
                    installer.install_resources(root)

    def test_unversioned_installation_is_not_overwritten(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / installer.EXPECTED_DIRECTORIES[0]).mkdir()
            with self.assertRaisesRegex(installer.ResourceInstallError, "clean directory"):
                installer.install_resources(root)

    def test_cli_prints_links_and_reports_missing_directory(self) -> None:
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            self.assertEqual(cli.main(["install-resources", "--print-links"]), 0)
        self.assertIn(installer.BUNDLE_REVISION, stdout.getvalue())

        stderr = io.StringIO()
        with mock.patch.dict("os.environ", {}, clear=True), contextlib.redirect_stderr(stderr):
            self.assertEqual(cli.main(["install-resources"]), 1)
        self.assertIn(DATA_ROOT_ENV, stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
