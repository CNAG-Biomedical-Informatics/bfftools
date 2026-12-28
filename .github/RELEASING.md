# Release Process

Publishing is manual. Pushing a tag starts no workflows. Stable releases use one annotated Git tag for Docker Hub first, then PyPI. No separate GitHub Release is needed. TestPyPI betas use committed `main` without a tag.

## Prerelease

1. Use a PEP 440 prerelease version such as `2.3.0b1` in `src/bff_tools/version.py`.
2. Run the unit suite, coverage gate, documentation build, wheel smoke test, packaged annotation test, and full external CINECA chromosome 22 release gate.
3. Commit the beta release metadata and push `main`. Do not create a beta tag.
4. Configure a TestPyPI trusted publisher for project `bfftools`, GitHub owner `CNAG-Biomedical-Informatics`, workflow `publish-testpypi.yml`, environment `testpypi`. The repository field must match the GitHub repository name at publish time.
5. Manually launch **Publish to TestPyPI** with `main` selected as the workflow ref. The workflow follows the same build, isolated-wheel test, artifact, and trusted-publishing handoff used by CBIcall.
6. Confirm the TestPyPI artifact independently without changing the system installation:

   ```bash
   python3 -m venv /tmp/bfftools-testpypi
   version=$(python3 -c 'import runpy; print(runpy.run_path("src/bff_tools/version.py")["VERSION"])')
   /tmp/bfftools-testpypi/bin/python -m pip install \
     --index-url https://test.pypi.org/simple/ \
     --extra-index-url https://pypi.org/simple/ \
     "bfftools==$version"

   /tmp/bfftools-testpypi/bin/bfftools --version
   /tmp/bfftools-testpypi/bin/bff-tools --version
   /tmp/bfftools-testpypi/bin/bfftools validate --check-schema
   ```

## Stable Release

1. Set the stable version in `src/bff_tools/version.py`, date `CHANGELOG.md`, and push the reviewed commit to `main`. Run **Build and test** manually and verify the release checks on that commit.
2. Confirm Docker Hub access to `manuelrueda/bfftools` and the PyPI trusted publisher: project `bfftools`, owner `CNAG-Biomedical-Informatics`, repository `bfftools`, workflow `publish-pypi.yml`, environment `pypi`.
3. Create and push the annotated tag for the tested commit, for example `git tag -a v2.3.0 TESTED_SHA -m "BFFtools 2.3.0"`, then `git push origin v2.3.0`.
4. In Actions, run **Docker build (multi-arch)** from `main` with `tag` set to `v2.3.0`. Wait for both platforms and the versioned and `latest` tags to publish. Verify with `docker buildx imagetools inspect manuelrueda/bfftools:2.3.0`.
5. Run **Publish to PyPI** from `main` with the same `tag`. It checks the Docker image revision and version, runs the test suite, and tests the wheel before publishing with OIDC.
6. Install the release in a fresh environment and verify both CLI names and `bfftools demo`. Run **Documentation** manually from `main` after the packages are live.

Never reuse a published Python version or move a stable release tag. TestPyPI and PyPI artifacts are immutable.
