<p align="center">
  <img src="docs-site/static/img/bfftools-mark.png" width="80" height="120" alt="BFFtools">
</p>

<h1 align="center">BFFtools</h1>

<p align="center">
  Convert Excel, VCF and SNP-array data to <strong>Beacon Friendly Format (BFF)</strong> for <strong>Beacon v2</strong>.
</p>

<p align="center">
  <a href="https://github.com/CNAG-Biomedical-Informatics/bfftools/actions/workflows/build-and-test.yml"><img src="https://github.com/CNAG-Biomedical-Informatics/bfftools/actions/workflows/build-and-test.yml/badge.svg" alt="Build and test"></a>
  <a href="https://github.com/CNAG-Biomedical-Informatics/bfftools/actions/workflows/build-and-test.yml"><img src="https://img.shields.io/badge/coverage-97%25-brightgreen.svg" alt="Coverage: 97%"></a>
  <a href="https://doi.org/10.1093/bioinformatics/btac568"><img src="https://img.shields.io/badge/DOI-10.1093%2Fbioinformatics%2Fbtac568-0969da" alt="DOI: 10.1093/bioinformatics/btac568"></a>
  <a href="https://github.com/CNAG-Biomedical-Informatics/bfftools/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-GPLv3-blue.svg" alt="GPLv3"></a>
</p>

<p align="center">
  <strong><a href="#quick-start">Quick start</a></strong> &middot;
  <a href="https://cnag-biomedical-informatics.github.io/bfftools/docs/workflows/data-beaconization/">Tutorial</a> &middot;
  <a href="https://cnag-biomedical-informatics.github.io/bfftools/">Documentation</a>
</p>

<p align="center">
  <a href="https://cnag-biomedical-informatics.github.io/bfftools/docs/workflows/data-beaconization/">
    <img src="docs-site/static/img/bfftools-demo.gif" width="100%" alt="The CINECA workbook produces six BFF collections. The separate VCF demo converts 1,044 variants and shows an OR4F5 allele in JSON and the standalone browser.">
  </a>
</p>

## Quick start

From the repository root, install the development version with Python 3.10 to 3.14:

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install .
bfftools doctor
bfftools demo
```

The demo converts an annotated VCF and validates **1,044 variants** without downloading annotation databases.
Open `bff-tools-demo/browser/bff-tools-demo.html` to explore the **17 panel-matched variants**.

[Docker, Apptainer and HPC](https://cnag-biomedical-informatics.github.io/bfftools/docs/getting-started/installation/) &middot;
[CLI reference](https://cnag-biomedical-informatics.github.io/bfftools/docs/reference/cli/)

<details>
<summary>Using the published PyPI release (2.0.13)</summary>

Install [beacon2-cbi-tools 2.0.13](https://pypi.org/project/beacon2-cbi-tools/2.0.13/) in a separate environment:

```bash
python3 -m pip install \
  beacon2-cbi-tools==2.0.13
```

This release uses `bff-tools`. The development version also accepts `bff-tools` as an alias for `bfftools`.

</details>

## Supported inputs

In BFFtools, **Beacon metadata** refers to six [Beacon v2 entities](https://docs.genomebeacons.org/models/):
individuals, biosamples, runs, analyses, cohorts and datasets.
Variants go into a separate collection, `genomicVariations`.

| Input | Command | Result |
| --- | --- | --- |
| Excel workbook | `bfftools validate` | One JSON file per populated sheet |
| BFF JSON | `bfftools validate` | Validation report only |
| VCF | `bfftools vcf` | BFF genomic variations |
| SNP-array TSV or TXT | `bfftools tsv` | VCF and BFF genomic variations |

Raw VCF and SNP-array inputs require the [annotation data](https://cnag-biomedical-informatics.github.io/bfftools/docs/getting-started/annotation-data/).
VCF and TSV conversion produces VRS Alleles by default. For older deployments, use `--variation-format legacy`.

<details>
<summary>Try the CINECA workbook</summary>

Download the [CINECA workbook](CINECA_synthetic_cohort_EUROPE_UK1/current/Beacon-v2-Models_CINECA_UK1.xlsx) as `cineca.xlsx` and run:

```bash
bfftools validate -i cineca.xlsx \
  -o bff-output
```

The workbook contains 10,018 records. Compare the output with the [reference JSON files](CINECA_synthetic_cohort_EUROPE_UK1/current/bff/).
For your own data, export a blank workbook with `bfftools validate --template-out metadata.xlsx` and fill only the sheets you need.

</details>

<details>
<summary>Data flow from source files to a Beacon service</summary>

![BFFtools produces portable BFF files and an optional browser report. Database storage and the Beacon API are separate.](docs-site/static/img/beaconization-workflow.svg)

</details>

## Roadmap

- Follow Beacon v2 developments, including VRS alignment.
- Move to Beacon v3 once the specification is finalized.

## Citation

Rueda M, Ariosa R (2022). [Beacon v2 Reference Implementation: a toolkit to enable federated sharing of genomic and phenotypic data](https://doi.org/10.1093/bioinformatics/btac568). *Bioinformatics*, btac568.

**Historical note:** Earlier versions of BFFtools were released as Beacon 2 Reference Implementation Tools and Beacon v2 CBI Tools.

## Author

Manuel Rueda, PhD &middot; [CNAG Biomedical Informatics](https://www.cnag.eu) &middot; [GPLv3 or later](LICENSE)

---

[![Docker build](https://github.com/CNAG-Biomedical-Informatics/bfftools/actions/workflows/docker-build-multi-arch.yml/badge.svg)](https://github.com/CNAG-Biomedical-Informatics/bfftools/actions/workflows/docker-build-multi-arch.yml)
[![Docker pulls](https://badgen.net/docker/pulls/manuelrueda/beacon2-cbi-tools?icon=docker&label=current-image-pulls)](https://hub.docker.com/r/manuelrueda/beacon2-cbi-tools/)
[![Documentation](https://github.com/CNAG-Biomedical-Informatics/bfftools/actions/workflows/documentation.yml/badge.svg)](https://github.com/CNAG-Biomedical-Informatics/bfftools/actions/workflows/documentation.yml)

<details>
<summary>Historical Docker pulls (deprecated images)</summary>

[![Historical Docker pulls](https://badgen.net/docker/pulls/manuelrueda/beacon2-ri-tools?icon=docker&label=beacon2-ri-tools-historical-pulls)](https://hub.docker.com/r/manuelrueda/beacon2-ri-tools/)
[![Historical EGA Docker pulls](https://badgen.net/docker/pulls/beacon2ri/beacon_reference_implementation?icon=docker&label=EGA-RI-historical-pulls)](https://hub.docker.com/r/beacon2ri/beacon_reference_implementation/)

</details>
