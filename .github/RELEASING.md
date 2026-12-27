# Release Process

TestPyPI betas are built manually from committed `main` without creating Git tags. Stable PyPI publication starts when an annotated `v*` tag is pushed. Docker publication remains manually dispatched against that same tag. This project does not create separate GitHub Releases.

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

1. Replace the prerelease version with the final version, update `CHANGELOG.md`, and rerun the release gates.
2. Configure a separate PyPI trusted publisher for `bfftools` with the current GitHub repository, workflow `publish-pypi.yml` and environment `pypi`.
3. Create and push an annotated tag for the accepted commit (for example, `v2.3.0`). The tag is the release record for this project and automatically starts **Publish to PyPI**.
4. Approve the protected `pypi` environment if prompted, then verify the trusted-publishing workflow completes.
5. Manually launch the multi-architecture Docker workflow and enter the same stable tag in `release_tag`.
6. Verify that the PyPI, Git tag, and Docker versions identify the same source revision.

Never reuse a published Python version or move a stable release tag. TestPyPI and PyPI artifacts are immutable.
