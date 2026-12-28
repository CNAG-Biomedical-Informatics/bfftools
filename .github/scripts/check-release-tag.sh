#!/usr/bin/env bash
# Shared by the manually dispatched Docker and PyPI workflows.
set -euo pipefail

if [[ ! "${RELEASE_TAG:-}" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    echo "Expected a stable release tag, for example v2.3.0" >&2
    exit 1
fi

ref="refs/tags/$RELEASE_TAG"
# checkout can materialize a tag as a commit ref. Fetch the actual tag object.
git fetch --force --no-tags origin "$ref:$ref"
if [[ "$(git cat-file -t "$ref")" != tag ]]; then
    echo "Release tag $RELEASE_TAG must be annotated" >&2
    exit 1
fi
revision="$(git rev-parse HEAD)"
if [[ "$(git rev-parse "$ref^{commit}")" != "$revision" ]]; then
    echo "$RELEASE_TAG does not point to the checked-out commit" >&2
    exit 1
fi
version=$(python3 -c 'import runpy; print(runpy.run_path("src/bff_tools/version.py")["VERSION"])')
if [[ "$RELEASE_TAG" != "v$version" ]]; then
    echo "$RELEASE_TAG does not match package version $version" >&2
    exit 1
fi
echo "Verified $RELEASE_TAG at $revision"
printf 'version=%s\nrevision=%s\n' "$version" "$revision" >> "$GITHUB_OUTPUT"
