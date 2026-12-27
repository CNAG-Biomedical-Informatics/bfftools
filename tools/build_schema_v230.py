"""Build the offline Beacon v2.3.0 schemas from pinned GA4GH source archives.

Run with a directory containing the four GitHub tarballs (see SOURCES) and a
new destination directory. Only the maintainer needs the source archives.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import tarfile
from functools import cache
from pathlib import Path
from urllib.parse import urldefrag, urljoin

from jsonschema import Draft202012Validator

SOURCES = {
    # local archive, repository, revision, archive subtree, public reference base
    "beacon": ("beacon", "907d43a3601cfa4dcabf2f9bb226fc5b63854c9b", "",
               "https://raw.githubusercontent.com/ga4gh/beacon/main/"),
    "vrs1": ("vrs", "01b12e9440edd172762dd7d540f28e0a2f836a4e", "schema/",
             "https://w3id.org/ga4gh/schema/vrs/1.3/"),
    "vrs": ("vrs", "16f261c1c990521fe26b9f5dd607d738d834b485", "schema/vrs/json/",
            "https://w3id.org/ga4gh/schema/vrs/v2/json/"),
    "gkm-core": ("gkm-core", "b5513320c2c67190f70b99695f21fb7269b0cf96", "schema/gkm-core/json/",
                 "https://w3id.org/ga4gh/schema/gkm-core/1.3.0/json/"),
}
MODEL = SOURCES["beacon"][3] + "models/json/beacon-v2-default-model/"
VRS1 = SOURCES["vrs1"][3] + "vrs.json"
EXTENSION = SOURCES["gkm-core"][3] + "Extension"
COLLECTIONS = ("analyses", "biosamples", "cohorts", "datasets",
               "genomicVariations", "individuals", "runs")


def read_sources(directory: Path) -> dict:
    documents = {}
    for key, (repo, revision, subtree, base) in SOURCES.items():
        prefix = f"{repo}-{revision}/{subtree}"
        with tarfile.open(directory / f"{key}.tar.gz") as archive:
            for entry in archive:
                if not entry.isfile() or not entry.name.startswith(prefix):
                    continue
                path = entry.name[len(prefix):]
                if key == "beacon" and not path.startswith(("models/json/", "framework/json/")):
                    continue
                if key in ("beacon", "vrs1") and not path.endswith(".json"):
                    continue
                documents[base + path] = archive.extractfile(entry).read()
    return documents


def dereference(documents: dict, root: str) -> dict:
    @cache
    def resolve(uri: str):
        path, fragment = urldefrag(uri)
        node = json.loads(documents[path])
        if fragment:
            if not fragment.startswith("/"):
                raise ValueError(f"Unknown fragment: {uri}")
            for part in fragment[1:].split("/"):
                node = node[part.replace("~1", "/").replace("~0", "~")]
        return inline(node, path)

    def inline(node, base):
        if isinstance(node, list):
            return [inline(value, base) for value in node]
        if not isinstance(node, dict):
            return node
        result = {}
        if "$ref" in node:
            target = urljoin(base, node["$ref"])
            # GKM extensions can contain extensions at any depth.
            if target == EXTENSION:
                result["$ref"] = "#/$defs/Extension"
            else:
                result.update(resolve(target))
            if base == VRS1:  # Draft 7 ignores siblings of $ref.
                return result
        for key, value in node.items():
            if key in ("$ref", "$id", "$schema", "$defs", "definitions"):
                continue
            if base == VRS1 and key == "deprecated" and isinstance(value, list):
                continue  # Non-assertive VRS annotation, not a 2020-12 boolean.
            value = inline(value, base)
            if key in result and value != result[key] and key not in (
                "title", "description", "example", "examples", "$comment"
            ):
                # Draft 2020-12 applies both the target and its sibling constraints.
                result = {"allOf": [result, {key: value}]}
            else:
                result[key] = value
        return result

    schema = {"$schema": Draft202012Validator.META_SCHEMA["$id"], **resolve(root)}
    if root == MODEL + "genomicVariations/defaultSchema.json":
        schema["$defs"] = {"Extension": resolve(EXTENSION)}
    Draft202012Validator.check_schema(schema)
    return schema


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    documents = read_sources(args.sources)
    collections = {}
    output = {}
    for name in COLLECTIONS:
        path = f"{name}/defaultSchema.json"
        schema = dereference(documents, MODEL + path)
        data = (json.dumps(schema, ensure_ascii=False, indent=2) + "\n").encode()
        output[path] = data
        collections[name] = {"path": path, "sha256": hashlib.sha256(data).hexdigest()}
    manifest = {
        "schemaVersion": "v2.3.0",
        "dereferenced": True,
        "origin": {
            "description": "GA4GH Beacon v2.3.0, models/json/beacon-v2-default-model",
            "repositoryRevision": SOURCES["beacon"][1],
            "sources": {key: f"https://codeload.github.com/ga4gh/{repo}/tar.gz/{revision}"
                        for key, (repo, revision, _, _) in SOURCES.items()},
            "normalization": [
                "Resolved relative and main URLs against the pinned Beacon tag.",
                "Inlined references, removing embedded schema IDs and unused definitions.",
                "Removed non-boolean deprecated annotations from VRS 1.3.",
                "Retained only #/$defs/Extension for recursive GKM extensions in genomicVariations.",
            ],
        },
        "collections": collections,
    }
    output["manifest.json"] = (json.dumps(manifest, indent=2) + "\n").encode()
    args.destination.mkdir(parents=True)
    for path, data in output.items():
        destination = args.destination / path
        destination.parent.mkdir(exist_ok=True)
        destination.write_bytes(data)


if __name__ == "__main__":
    main()
