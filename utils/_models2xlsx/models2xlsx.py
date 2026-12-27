#!/usr/bin/env python3
"""Generate the Beacon v2 metadata workbook from dereferenced model schemas."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any, Iterable, Sequence


COLLECTIONS = (
    "analyses",
    "biosamples",
    "cohorts",
    "datasets",
    "genomicVariations",
    "individuals",
    "runs",
)


def _fields(schema: dict[str, Any], path: str, depth: int = 1) -> Iterable[str]:
    """Only a top-level array uses '_'; nested arrays and unions stay JSON cells."""
    array = schema.get("type") == "array"
    children = schema.get("items", {}) if array and depth == 1 else schema
    properties = children.get("properties", {})
    if not properties or depth == 4 or (array and depth > 1):
        yield path
        return
    separator = "_" if array else "."
    for name, child in sorted(properties.items()):
        yield from _fields(child, path + separator + name, depth + 1)


def headers_from_schema(schema_path: Path, *, legacy: bool = False) -> list[str]:
    schema = json.loads(schema_path.read_bytes())
    properties = schema["properties"]
    # The original Perl template omitted free-form info and sorted all columns.
    # In new workbooks put identifiers and other required fields first.
    required = [] if legacy else schema.get("required", [])
    fields = []
    for name in [*required, *sorted(properties.keys() - set(required))]:
        if legacy and name == "info":
            continue
        fields.extend(_fields(properties[name], name))
    if schema_path.parent.name in {"cohorts", "datasets"}:
        fields.extend(("ids.individualIds", "ids.biosampleIds"))
    return fields


def collection_headers(schema_dir: Path) -> dict[str, list[str]]:
    manifest = schema_dir / "manifest.json"
    legacy = manifest.is_file() and json.loads(manifest.read_bytes()).get("schemaVersion") == "v2.0.0"
    result: dict[str, list[str]] = {}
    for collection in COLLECTIONS:
        schema_path = schema_dir / collection / "defaultSchema.json"
        if not schema_path.is_file():
            raise FileNotFoundError(f"missing dereferenced schema: {schema_path}")
        result[collection] = headers_from_schema(schema_path, legacy=legacy)
    return result


def write_csv_files(headers: dict[str, list[str]], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    for collection, fields in headers.items():
        with (output_dir / f"{collection}.csv").open(
            "w", encoding="utf-8", newline=""
        ) as handle:
            csv.writer(handle, lineterminator="\n").writerow(fields)


def create_workbook(headers: dict[str, list[str]]):
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter
    except ImportError as exc:  # pragma: no cover - normal project installs include it
        raise RuntimeError(
            "workbook generation requires openpyxl; install bfftools first"
        ) from exc

    workbook = Workbook()
    workbook.remove(workbook.active)
    header_font = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
    header_fill = PatternFill("solid", fgColor="145C66")
    for collection, fields in headers.items():
        worksheet = workbook.create_sheet(collection)
        worksheet.append(fields)
        worksheet.freeze_panes = "B2" if fields[0] in ("id", "variantInternalId") else "A2"
        worksheet.row_dimensions[1].height = 24
        for cell in worksheet[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(vertical="center")
        for index, field in enumerate(fields, start=1):
            column = worksheet.column_dimensions[get_column_letter(index)]
            column.width = min(max(len(field) + 4, 20), 64)
            # Keep Excel from converting ISO dates to numeric serials.
            if "date" in field.lower():
                column.number_format = "@"
    workbook.active = workbook["individuals"]
    return workbook


def default_schema_dir() -> Path:
    schema_root = Path(__file__).resolve().parents[2] / "src" / "bff_tools" / "schemas"
    pointer = schema_root / "CURRENT"
    try:
        version = pointer.read_text(encoding="utf-8").strip()
    except OSError as exc:
        raise FileNotFoundError(f"cannot read current schema version: {pointer}") from exc
    schema_dir = schema_root / version
    if not schema_dir.is_dir():
        raise FileNotFoundError(
            f"current schema directory does not exist for {version}: {schema_dir}"
        )
    return schema_dir


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Generate the Beacon-v2-Models XLSX template from the packaged "
            "dereferenced schemas."
        )
    )
    parser.add_argument(
        "--schema-dir",
        type=Path,
        default=default_schema_dir(),
        help="directory containing one defaultSchema.json per Beacon collection",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).with_name("Beacon-v2-Models_template.xlsx"),
        help="generated XLSX path",
    )
    parser.add_argument(
        "--csv-dir",
        type=Path,
        default=Path(__file__).with_name("data"),
        help="directory for the intermediate one-row CSV files",
    )
    parser.add_argument(
        "--no-csv",
        action="store_true",
        help="do not retain the intermediate CSV files",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    headers = collection_headers(args.schema_dir)
    if not args.no_csv:
        write_csv_files(headers, args.csv_dir)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    create_workbook(headers).save(args.output)
    print(f"Wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
