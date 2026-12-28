---
title: Quick Start
---

Build and validate BFF metadata, process raw or compatibly annotated VCFs, and convert supported SNP-array input.

## Which Command Do I Need?

| Starting data | Command | Result |
|---|---|---|
| XLSX metadata workbook | `bfftools validate` | Validated BFF JSON collections |
| Existing BFF JSON | `bfftools validate` | Validation report only |
| Raw or annotated VCF | `bfftools vcf` | BFF `genomicVariations` |
| Supported SNP-array TSV/TXT | `bfftools tsv` | BFF `genomicVariations` |
| External annotation bundle | `bfftools install-resources` | Verified local annotation resources |
| Existing genomic BFF | `bfftools browser` | Local variant browser and SQLite database |
| Packaged annotated example | `bfftools demo` | Validated BFF and standalone browser |

Raw VCF and TSV input is annotated by default and requires the external annotation data. Only an already annotated VCF can use `--no-annotate`.

:::info[Configuration inputs]
The optional **parameter file** (`-p`) stores run choices such as `genome`, `datasetid`, and `browser`. The installed package already contains the standard annotation-resource layout; `BFF_TOOLS_DATA` selects its external root. Use `-c` only for a different layout or site-specific executable paths.
:::

:::warning[Research use]
The toolkit prepares research data and annotations. It is not a medical device and its output must not be used by itself for clinical or medical decisions. See the [full disclaimer](../about/disclaimer).
:::

## 1. Check the Command

:::note[Command name]
[BFFtools 2.3.0](installation) uses `bfftools`. The alias `bff-tools` accepts the same options.
:::

```bash
bfftools --version
bfftools --help
bfftools doctor
```

The primary user commands are `validate`, `vcf`, `tsv`, and `install-resources`. The `doctor` command checks what the current installation can run without executing a pipeline. Before external data is configured, its expected final status is `CORE READY`; the `demo` command is a resource-free first run, while `test` is a developer integration check.

## 2. Run the Packaged Demo

Confirm the installed converter, validator, and browser without downloading the annotation bundle:

```bash
bfftools demo
```

This converts a packaged, fully annotated GRCh37 VCF fixture and writes `bff-tools-demo/vcf/genomicVariationsVcf.json.gz`, a standalone browser, and a short `README.txt`. It does not run SnpEff, dbNSFP, ClinVar, or COSMIC annotation; raw VCFs still require the external resources. Pass `--output-dir DIR` to choose another new directory or `--no-browser` to skip browser generation.

Open `bff-tools-demo/browser/index.html`, choose **Open database** and select `variants.sqlite` beside it. The [variant browser](../workflows/variant-browser) includes all 1,044 variants. Search for `OR4F5` to see 122 matches, or select **Panel report** to see 17 HIGH or MODERATE matches.

## 3. Create and Validate Metadata JSON

Export the blank Beacon 2.3.0 workbook:

```bash
bfftools validate --template-out metadata.xlsx
```

Fill only the sheets you need. For example, filling just `individuals` produces only `individuals.json`. Convert and validate the populated sheets:

```bash
bfftools validate -i metadata.xlsx -o bff
```

The output directory contains collections such as `individuals.json`, `biosamples.json`, `analyses.json`, and `datasets.json`. Only collections that pass validation are written by default. For an older workbook, add [`--schema-version 2.0.0`](../reference/validation-and-reproducibility#schema-versions).

Existing JSON follows a validation-only path and is not rewritten:

```bash
bfftools validate -i bff/individuals.json bff/biosamples.json
```

## 4. Convert and Annotate Variants

For most raw VCFs, first prepare the [annotation data](annotation-data), then run:

```bash
export BFF_TOOLS_DATA=/absolute/path/to/bfftools-data
bfftools install-resources
bfftools doctor --genome hg38
bfftools vcf \
  -i cohort.vcf.gz \
  --genome hg38 \
  --dataset-id cohort-1 \
  --annotate \
  -o cohort-bff
```

For a repeatable run, put the same choices in an optional parameter file:

```yaml title="cohort.yaml"
genome: hg38
datasetid: cohort-1
projectdir: cohort-bff
annotate: true
browser: true
```

Then keep the command shorter:

```bash
bfftools vcf -i cohort.vcf.gz -p cohort.yaml
```

CLI options override values from `cohort.yaml`. See [Configuration](../reference/configuration) for all accepted keys and defaults.

If the VCF is **biallelic** (one ALT per record) and already contains a compatible SnpEff `ANN` header and annotations, disable re-annotation explicitly. dbNSFP and ClinVar fields are still strongly recommended for complete output:

```bash
bfftools vcf -i cohort.annotated.vcf.gz \
  --genome hg38 --dataset-id cohort-1 --no-annotate -o cohort-bff
```

The primary output is:

```text
cohort-bff/vcf/genomicVariationsVcf.json.gz
```

Add `--browser` to generate an offline browser alongside the BFF output:

```bash
bfftools vcf -i cohort.vcf.gz \
  --genome hg38 --dataset-id cohort-1 \
  --browser -o cohort-bff-browser
```

If the BFF already exists, skip conversion and build only the browser:

```bash
bfftools browser -i cohort-bff/vcf/genomicVariationsVcf.json.gz -o browser
```

## 5. Convert SNP-Array Data

TSV/TXT conversion needs a sample identifier, the matching reference assembly, and the annotation bundle selected above:

```bash
bfftools tsv \
  -i genotypes.txt.gz \
  --sample-id sample-1 \
  --genome hg19 \
  --dataset-id cohort-1 \
  -o sample-1-bff
```

The command creates a VCF intermediate, annotates it, and converts it through the same production VCF-to-BFF path. `--no-annotate` is not accepted for TSV input.

## 6. Verify Annotation and Output

Annotation-enabled runs retain normalized and annotated VCF intermediates. Inspect representative ANN, dbNSFP, ClinVar, and COSMIC fields and record every database version with the run.

```bash
bfftools validate -i cohort-bff/vcf/genomicVariationsVcf.json.gz --gv-vcf
```

See [Configuration](../reference/configuration) for the profile, [Annotation Data](annotation-data) for the complete setup and integration test, and [Outputs](../reference/outputs) for the resulting directory layout.

The [end-to-end tutorial](../workflows/data-beaconization) connects the metadata and variant workflows. The [GRCh38 worked example](../examples/hg38) shows how the included 1000 Genomes subset was prepared, and the [FAQ](../troubleshooting/faq) covers common errors and fixes.
