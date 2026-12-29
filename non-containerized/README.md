# Direct Installation from PyPI or Source

Use a direct installation when the host or HPC environment already manages Python, Java, bcftools, and reference data through packages or environment modules.

Perl, `xlsx2csv`, MongoDB, `mongosh`, and MongoDB Database Tools are not application dependencies.

## Requirements

- Linux on `amd64` or `arm64`;
- Python 3.10 or newer;
- Java, bcftools, SnpEff, and SnpSift for raw VCF or TSV annotation;
- the external FASTA, dbNSFP, ClinVar, and COSMIC resources;
- sufficient temporary and output storage for retained annotation intermediates.

Metadata validation and conversion of a compatibly annotated VCF need only Python and the installed package.

## 1. Install the Released Package

Install BFFtools in a new Python environment:

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install bfftools==2.3.0
```

Verify it:

```bash
bfftools --version
bfftools validate --help
bfftools vcf --help
bfftools install-resources --help
```

## 2. Install from a Source Checkout

Install from a source checkout for development or an unreleased version:

```bash
git clone https://github.com/CNAG-Biomedical-Informatics/bfftools.git
cd bfftools
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install .
bfftools --version
```

To run directly from a checkout, use `bin/bfftools`.

## 3. Validate Metadata

```bash
bfftools validate --template-out metadata.xlsx
bfftools validate -i metadata.xlsx -o bff
```

No annotation bundle is needed for this step.

## 4. Install the Annotation Runtime

For raw VCF and TSV input, the standard configuration uses bcftools, SnpEff, SnpSift and reference data from the bundle. It expects Java at `/usr/bin/java`. On Debian or Ubuntu, install the runtime and extraction tools if missing:

```bash
sudo apt-get update
sudo apt-get install --no-install-recommends default-jre-headless tar gzip
/usr/bin/java -version
```

If Java comes from an HPC module or a different path, [configure its absolute path](https://cnag-biomedical-informatics.github.io/bfftools/docs/getting-started/installation/#java-works-in-my-shell-but-doctor-cannot-find-it). Select the [annotation bundle](https://cnag-biomedical-informatics.github.io/bfftools/docs/getting-started/annotation-data/) and check the assembly you plan to use:

```bash
export BFF_TOOLS_DATA=/absolute/path/to/bfftools-data
bfftools install-resources  # Skip for an existing installation
bfftools doctor --genome hg38
```

The installed package contains the standard resource layout. Use `--config` or `BFF_TOOLS_CONFIG` only when the bundle layout or site-managed executable paths differ from that default.

## 5. Annotate and Convert

```bash
bfftools vcf -i cohort.vcf.gz \
  --genome hg38 \
  --dataset-id cohort-1 \
  -o cohort-bff
```

Annotation is enabled by default. For a VCF that already has a compatible SnpEff `ANN` header and annotations:

```bash
bfftools vcf -i cohort.annotated.vcf.gz \
  --genome hg38 \
  --dataset-id cohort-1 \
  --no-annotate \
  -o cohort-bff
```

TSV input cannot disable annotation because the generated VCF does not contain ANN data.

## 6. Test the Installation

Install test dependencies in a source checkout and run the normal suite:

```bash
python3 -m pip install ".[test]"
pytest -q
```

Before processing a cohort, run a small representative VCF with the production configuration and validate its output.

Project and bundle maintainers can additionally run the developer integration test:

```bash
export BFF_TOOLS_DATA=/absolute/path/to/bfftools-data
bfftools test
```

That test covers normalization, SnpEff, dbNSFP, ClinVar, COSMIC, VCF-to-BFF conversion, schema validation, and semantic comparison with the versioned reference output. It is not required for routine beaconization.

## Troubleshooting

- **Python import failure:** reactivate the intended virtual environment and reinstall the package.
- **Executable not available:** use an absolute executable path in a custom configuration or load the required module before running.
- **Configured file missing:** verify `BFF_TOOLS_DATA`, assembly selection, architecture, and filesystem permissions.
- **SnpEff database missing:** verify the `snpeffdata` directory in the resolved configuration. `bfftools` supplies it with `-dataDir` and disables network downloads.
- **Output directory exists:** choose a new `-o` path; runs do not overwrite previous results.

MongoDB clients are optional downstream tools and must be installed separately.
