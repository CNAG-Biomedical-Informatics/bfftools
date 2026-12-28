from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Callable

from .config import DATA_ROOT_ENV


BUNDLE_REVISION = "r3"
BUNDLE_NAME = f"bfftools-data-{BUNDLE_REVISION}.tar.gz"
CHECKSUM_NAME = f"{BUNDLE_NAME}.sha256"
MANIFEST_SHA256 = "585359784c8ce08d496d0e5e62bf250d3ad9779befabdb4299ecb6deda1c9c6c"
PART_NAMES = tuple(f"{BUNDLE_NAME}.part-{index:02d}" for index in range(7))
FOLDER_URL = "https://drive.google.com/drive/folders/1dGSM-0F-855NjkDCkyIPCYItCF9hragT"
BUNDLE_FILES = {
    CHECKSUM_NAME: "178LHkzI8dZ5VB7_IhLmALtfcsbeOrqu3",
    PART_NAMES[0]: "11PjCf4gGhaM9qAdRDW-mE_or1kj_l9wU",
    PART_NAMES[1]: "1ttIn_xMBOCcxGKufQ5TwaqWoDAkct2ic",
    PART_NAMES[2]: "17r3Yr6kIqNpdX_xYw5zfPl4Jn6gQoIiB",
    PART_NAMES[3]: "1Fagi3Yb0jaD9LKkOVqlVdNss1LjX9OVd",
    PART_NAMES[4]: "1xwBVR2D9SlaasBVkSkIyyhFdmiytzxn5",
    PART_NAMES[5]: "1wMhCtTA2EeV-dzE_dsl82lZQJISCWSP2",
    PART_NAMES[6]: "1qqmz7sK5B_CP8IyBvVhQqyAnaPTpmk1J",
}
EXPECTED_DIRECTORIES = ("databases", "soft")
INSTALL_MARKER = f".bfftools-data-{BUNDLE_REVISION}.installed"


class ResourceInstallError(RuntimeError):
    pass


def google_drive_url(file_id: str) -> str:
    return f"https://drive.google.com/uc?export=download&id={file_id}"


def resolve_data_directory(value: str | None = None) -> Path:
    configured = value or os.environ.get(DATA_ROOT_ENV)
    if not configured:
        raise ResourceInstallError(
            f"Set {DATA_ROOT_ENV} or pass --data-dir to select the installation directory"
        )
    return Path(configured).expanduser().resolve()


def print_download_links() -> None:
    print(f"BFFtools annotation bundle {BUNDLE_REVISION}")
    print(f"Folder: {FOLDER_URL}")
    print(f"Manifest SHA-256: {MANIFEST_SHA256}")
    for filename, file_id in BUNDLE_FILES.items():
        print(f"{filename}\n  {google_drive_url(file_id)}")


def _gdown_download(url: str, destination: Path) -> object:
    try:
        import gdown
    except ImportError as exc:  # pragma: no cover - declared package dependency
        raise ResourceInstallError(
            "Automatic download requires gdown; reinstall bfftools"
        ) from exc
    try:
        return gdown.download(url, str(destination), quiet=False, resume=True)
    except Exception as exc:
        raise ResourceInstallError(
            f"Google Drive download failed for {destination.name}: {exc}. "
            "Completed bundle parts were retained; rerun later to resume this "
            "download, or use --print-links for manual download."
        ) from exc


def download_if_missing(
    data_dir: Path,
    filename: str,
    *,
    downloader: Callable[[str, Path], object] = _gdown_download,
) -> Path:
    destination = data_dir / filename
    if destination.is_file() and destination.stat().st_size > 0:
        print(f"Found {filename}; skipping download")
        return destination
    if destination.exists():
        destination.unlink()
    print(f"Downloading {filename}")
    result = downloader(google_drive_url(BUNDLE_FILES[filename]), destination)
    if result is None or not destination.is_file() or destination.stat().st_size == 0:
        raise ResourceInstallError(
            f"Download failed for {filename}. Use --print-links for manual download."
        )
    return destination


def read_part_checksums(path: Path) -> dict[str, str]:
    # Authenticate the small manifest before downloading any multi-GB parts.
    try:
        with path.open("rb") as handle:
            manifest = handle.read(4096)
    except OSError as exc:
        raise ResourceInstallError(f"Cannot read checksum manifest {path}: {exc}") from exc
    if hashlib.sha256(manifest).hexdigest() != MANIFEST_SHA256:
        raise ResourceInstallError(
            f"SHA-256 mismatch for {path.name}. Remove only this manifest and rerun "
            "bfftools install-resources."
        )
    checksums = {}
    for line in manifest.decode("ascii").splitlines():
        digest, filename = line.split()
        checksums[filename] = digest
    if set(checksums) != set(PART_NAMES):
        raise ResourceInstallError("Checksum manifest does not cover all archive parts")
    return checksums


def assemble_archive(data_dir: Path, checksums: dict[str, str]) -> Path:
    archive = data_dir / BUNDLE_NAME
    temporary = None
    print(f"Assembling {BUNDLE_NAME}")
    try:
        with tempfile.NamedTemporaryFile(
            dir=data_dir, prefix=f".{BUNDLE_NAME}.", suffix=".tmp", delete=False
        ) as output:
            temporary = Path(output.name)
            for name in PART_NAMES:
                print(f"  verifying {name} (SHA-256)", flush=True)
                digest = hashlib.sha256()
                with (data_dir / name).open("rb") as source:
                    while chunk := source.read(8 * 1024 * 1024):
                        digest.update(chunk)
                        output.write(chunk)
                if digest.hexdigest() != checksums[name]:
                    raise ResourceInstallError(
                        f"SHA-256 mismatch for {name}. Remove only this part and rerun "
                        "bfftools install-resources."
                    )
        temporary.replace(archive)
    except OSError as exc:
        raise ResourceInstallError(f"Cannot assemble {archive}: {exc}") from exc
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    print("All bundle-part SHA-256 checksums passed")
    return archive


def bundle_marker(data_dir: Path) -> Path:
    marker = data_dir / INSTALL_MARKER
    # r3 was renamed without changing the extracted databases or executables.
    previous = data_dir / ".beacon2-cbi-tools-data-r3.installed"
    return previous if not marker.exists() and previous.is_file() else marker


def layout_is_ready(data_dir: Path) -> bool:
    return all((data_dir / name).is_dir() for name in EXPECTED_DIRECTORIES)


def extract_archive(
    archive: Path,
    data_dir: Path,
    *,
    run: Callable[..., subprocess.CompletedProcess[object]] = subprocess.run,
) -> None:
    tar = shutil.which("tar")
    if tar is None:
        raise ResourceInstallError("The 'tar' command is required to extract the bundle")
    print(f"Extracting {archive.name} into {data_dir}")
    try:
        run([tar, "-xzf", str(archive), "-C", str(data_dir)], check=True)
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ResourceInstallError(f"Cannot extract {archive}: {exc}") from exc
    if not layout_is_ready(data_dir):
        expected = ", ".join(EXPECTED_DIRECTORIES)
        raise ResourceInstallError(
            f"Extraction finished without the expected directories: {expected}"
        )


def install_resources(data_dir: Path) -> Path:
    data_dir.mkdir(parents=True, exist_ok=True)
    marker = bundle_marker(data_dir)
    if marker.is_file() and layout_is_ready(data_dir):
        if marker.read_text(encoding="utf-8").strip() != BUNDLE_REVISION:
            raise ResourceInstallError(f"Unexpected bundle revision in {marker}")
        (data_dir / "tmp").mkdir(exist_ok=True)
        print(f"Annotation resources already installed in {data_dir}")
        return data_dir
    if any((data_dir / name).exists() for name in EXPECTED_DIRECTORIES):
        raise ResourceInstallError(
            f"{data_dir} contains an unversioned or incomplete annotation layout. "
            "Install r3 into a clean directory to avoid retaining files from an older bundle."
        )

    manifest = download_if_missing(data_dir, CHECKSUM_NAME)
    checksums = read_part_checksums(manifest)
    for name in PART_NAMES:
        download_if_missing(data_dir, name)
    archive = assemble_archive(data_dir, checksums)
    extract_archive(archive, data_dir)
    (data_dir / "tmp").mkdir(exist_ok=True)
    (data_dir / INSTALL_MARKER).write_text(f"{BUNDLE_REVISION}\n", encoding="utf-8")
    print(f"Annotation resources installed in {data_dir}")
    print(f"Set {DATA_ROOT_ENV}={data_dir}")
    return data_dir
