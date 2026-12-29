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

On Linux, use Python 3.10 through 3.14 with SQLite support, Bash and gzip. On Debian or Ubuntu, install any missing prerequisites with:

```bash
sudo apt-get update
sudo apt-get install python3 python3-venv bash gzip
```

Create a virtual environment and activate it:

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install bfftools==2.3.0
bfftools --version
bfftools doctor
bfftools demo
```

:::tip[When is CORE READY enough?]
`CORE READY (annotation not configured)` is enough for metadata, compatible pre-annotated VCFs and the browser. The [demo](quick-start#2-run-the-packaged-demo) converts and validates an annotated VCF and builds a browser. It does **not** test Java or raw VCF annotation.
:::

## Enable Raw VCF and SNP-Array Annotation

:::warning[Java for pip and source installations]
The published Docker image includes Java. **pip does not install Java.** BFFtools calls `/usr/bin/java` directly by default, even if another Java runtime is available on your `PATH` or under `BFF_TOOLS_DATA`. The standard configuration uses bcftools and the SnpEff and SnpSift JARs from the bundle.
:::

Check `/usr/bin/java -version`. If missing, install a Java runtime and tar (needed for extraction). On Debian or Ubuntu:

```bash
sudo apt-get install default-jre-headless tar
/usr/bin/java -version
```

On a managed cluster, load the site's Java module or use [Apptainer](apptainer). If Java is installed elsewhere, follow the steps below.

Point `BFF_TOOLS_DATA` at the directory containing `databases/` and `soft/`. For a **new** [bundle installation](annotation-data), reserve at least 200 GB.

```bash
export BFF_TOOLS_DATA=/absolute/path/to/bfftools-data
bfftools install-resources  # Skip for an existing installation
bfftools doctor --genome hg19
```

Replace `hg19` with `hg38` or `hs37` as appropriate. Look for `READY`, then try a small representative raw VCF. Repeat the activation and exports in each new shell or batch job.

## Troubleshoot Installation

:::info[Where to start when doctor reports NOT READY]
If **Core** passes, read the first failure under **Annotation Resources**. A blocked **Packaged integration test** can be a consequence of the same failure. Fix the reported path and rerun `doctor` before reinstalling anything.
:::

### Java works in my shell but doctor cannot find it

Run `command -v java` and `java -version` in the same shell or job as BFFtools. If the executable is not at `/usr/bin/java`, copy the packaged configuration once. **Do not edit files in `site-packages`.**

```bash
mkdir -p "$HOME/.config/bfftools"
cp -n "$(python -c 'from bff_tools.config import PACKAGED_CONFIG_PATH; print(PACKAGED_CONFIG_PATH)')" "$HOME/.config/bfftools/config.yaml"
export BFF_TOOLS_CONFIG="$HOME/.config/bfftools/config.yaml"
```

Edit `javabin` in that copy to match the absolute path from `command -v java`, for example:

```yaml
javabin: /opt/jdk/bin/java
```

Keep `BFF_TOOLS_DATA` set and rerun `bfftools doctor --genome hg19`. A [custom configuration](../reference/configuration) checks the configured paths rather than the standard bundle revision marker.

### Other common failures

| Symptom | What to check |
|---|---|
| `bfftools: command not found` | Reactivate the environment with `. .venv/bin/activate` from its parent directory. Check `python -m pip show bfftools`. |
| Missing Bash or compression | Install Bash and gzip. Check `command -v bash` and `/bin/gzip --version`. |
| SQLite fails | Run `python -c "import sqlite3; print(sqlite3.sqlite_version)"`. If the import fails, recreate the environment with a Python build that includes SQLite. |
| bcftools exists but will not run | Run the exact executable reported by `doctor` with `--version`. Check `uname -m`, execute permissions, missing shared libraries and whether the filesystem is mounted `noexec`. Use an executable location or configure a working `bcftools` path. |
| Temporary directory not writable | Check `$BFF_TOOLS_DATA/tmp`. For a read-only shared bundle, set `tmpdir` in your configuration copy to an existing writable scratch directory. |
| Unexpected configuration or data root | Check `printenv BFF_TOOLS_CONFIG BFF_TOOLS_DATA` for stale paths. Use `unset BFF_TOOLS_CONFIG` to restore the packaged configuration. |

## Supported Platforms

- Linux on x86-64 or ARM64;
- Python 3.10 through 3.14 for PyPI and source installations;
- at least 4 GB RAM for basic use;
- memory sized for Java/SnpEff and cohort scale for annotation;
- at least 200 GB free for the maintained annotation bundle and more for intermediates.
