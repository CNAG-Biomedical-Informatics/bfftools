---
title: Install
---

**BFFtools** provides the `bfftools` command. Existing scripts can keep using `bff-tools`.

:::note[Which version do I need?]
For the new command and Beacon 2.3.0 validation, [install from source](from-source). The published 2.0.13 package and image use the name `beacon2-cbi-tools` and provide only the `bff-tools` command.
:::

| Environment | Recommended path | Why |
|---|---|---|
| Python environment | [PyPI](https://pypi.org/project/beacon2-cbi-tools/) | Smallest installation for validation, pre-annotated VCF conversion, and standalone report generation |
| HPC cluster | [Apptainer / Singularity](apptainer) | No daemon or root runtime; immutable image works with schedulers and bind-mounted reference data |
| Workstation or server | [Docker](docker) | Reproducible dependencies and the shortest setup when Docker is available |
| Managed host or module stack | [From source](from-source) | Direct control over Python, Java, bcftools, and scheduler modules |

Containerized execution is the primary route for HPC and shared infrastructure. It keeps the application reproducible while the large, frequently reused biological databases remain on high-throughput shared storage.

## Install from PyPI

Create an isolated Python environment and install the published package:

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install beacon2-cbi-tools==2.0.13
bff-tools --version
bff-tools doctor
```

The new PyPI distribution will be called `bfftools`. Use a fresh environment when switching from `beacon2-cbi-tools` because both distributions install the same Python module and `bff-tools` launcher.

Before installing external annotation data, `doctor` should finish with `CORE READY (annotation not configured)`. This is a successful result: metadata validation, compatible pre-annotated VCF conversion, and standalone browser generation are available.

The PyPI package provides the Python application, bundle installer, default annotation-resource layout, schemas, templates, panels, and browser assets. It does not contain the large external annotation bundle. Metadata validation and conversion of a compatible pre-annotated VCF can run immediately; raw VCF and TSV workflows also require the annotation layer described below.

Install and select that bundle without editing anything under `site-packages`:

```bash
export BFF_TOOLS_DATA=/absolute/path/to/beacon2-cbi-tools-data
bff-tools install-resources
```

## Two Installation Layers

1. Install the application from PyPI, Docker, Apptainer, or source.
2. Prepare the [annotation data](annotation-data) used by most real-world VCF workflows and export `BFF_TOOLS_DATA`.

Metadata validation can run after layer 1. Raw VCF and TSV conversion requires both layers. A VCF with a compatible SnpEff `ANN` header can skip re-annotation with `--no-annotate` and still use the same converter.

## Supported Platforms

- Linux on x86-64 or ARM64;
- Python 3.10 through 3.14 for PyPI and source installations;
- at least 4 GB RAM for basic use;
- memory sized for Java/SnpEff and cohort scale for annotation;
- at least 200 GB free for the maintained annotation bundle and more for intermediates.

## Verify the Application

Run these checks with `bfftools` (or `bff-tools` on 2.0.13):

```bash
bfftools --version
bfftools doctor
bfftools validate --help
bfftools vcf --help
bfftools install-resources --help
bfftools demo
```

The doctor verifies packaged assets and reports readiness by capability without running a pipeline. The demo then exercises conversion, schema validation, and browser generation without the external bundle. After preparing annotation data, run `bfftools doctor --genome NAME` and process a small representative raw VCF with the production configuration before starting a cohort-scale run. Project and bundle maintainers can additionally run the [packaged compact integration test](annotation-data#packaged-integration-test).
