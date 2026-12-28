---
title: Install
---

| Environment | Recommended path | Why |
|---|---|---|
| Python environment | [PyPI](https://pypi.org/project/bfftools/) | Smallest installation for validation, pre-annotated VCF conversion, and standalone report generation |
| HPC cluster | [Apptainer / Singularity](apptainer) | No daemon or root runtime; immutable image works with schedulers and bind-mounted reference data |
| Workstation or server | [Docker](docker) | Reproducible dependencies and the shortest setup when Docker is available |
| Managed host or module stack | [From source](from-source) | Direct control over Python, Java, bcftools, and scheduler modules |

## Install from PyPI

Create an isolated Python environment and install the published package:

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install bfftools==2.3.0
bfftools --version
bfftools doctor
```

`CORE READY (annotation not configured)` means you can validate metadata, convert compatible pre-annotated VCFs and build browsers. The package includes schemas, templates and panels.

Raw VCFs and SNP arrays also require the [annotation bundle](annotation-data). Reserve at least 200 GB before installing it:

```bash
export BFF_TOOLS_DATA=/absolute/path/to/bfftools-data
bfftools install-resources
```

## Supported Platforms

- Linux on x86-64 or ARM64;
- Python 3.10 through 3.14 for PyPI and source installations;
- at least 4 GB RAM for basic use;
- memory sized for Java/SnpEff and cohort scale for annotation;
- at least 200 GB free for the maintained annotation bundle and more for intermediates.

## Verify the Application

```bash
bfftools demo
```

The [demo](quick-start#2-run-the-packaged-demo) runs conversion, validation and browser generation without external data. For annotation, check `bfftools doctor --genome NAME` and try a small raw VCF before processing a cohort.
