---
title: Quick Start
---

## Which Command Do I Need?

| Starting data | Command | Result |
|---|---|---|
| XLSX metadata workbook | `bfftools validate` | Validated BFF JSON collections |
| Existing BFF JSON | `bfftools validate` | Validation report only |
| Raw or annotated VCF | `bfftools vcf` | BFF `genomicVariations` |
| Supported SNP-array TSV/TXT | `bfftools tsv` | BFF `genomicVariations` |
| External annotation bundle | `bfftools install-resources` | Verified local annotation resources |
| Existing genomic BFF | `bfftools browser` | Local variant browser and SQLite database |
| Installation or resource check | `bfftools doctor` | Available features and missing resources |
| Packaged annotated example | `bfftools demo` | Validated BFF and standalone browser |

## 1. Check the Command

:::note[Command name]
[BFFtools 2.3.0](installation) uses `bfftools`. The alias `bff-tools` accepts the same options.
:::

```bash
bfftools --version
bfftools --help
bfftools doctor
```

`CORE READY` is expected without annotation data.

## 2. Run the Packaged Demo

No external resources are needed.

```bash
bfftools demo
```

The demo converts an annotated GRCh37 VCF and writes `bff-tools-demo/vcf/genomicVariationsVcf.json.gz`, a browser and `README.txt`.

Open `bff-tools-demo/browser/index.html`, choose **Open database** and select `variants.sqlite`. Search for `OR4F5` (122 of 1,044 variants) or choose **Panel report** (17 matches).

## 3. Create and Validate Metadata JSON

Export the blank Beacon 2.3.0 workbook:

```bash
bfftools validate --template-out metadata.xlsx
```

Fill only the sheets you need, then convert the workbook:

```bash
bfftools validate -i metadata.xlsx -o bff
```

Each valid sheet produces one file, such as `bff/individuals.json`. For older workbooks, add [`--schema-version 2.0.0`](../reference/validation-and-reproducibility#schema-versions).

Validate existing JSON without rewriting it:

```bash
bfftools validate -i bff/individuals.json bff/biosamples.json
```

## 4. Convert and Annotate Variants

Raw VCFs require the [annotation bundle](annotation-data) (at least 200 GB). Use a new output directory for each run.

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

<details>
<summary>Reuse settings with a YAML file</summary>

```yaml title="cohort.yaml"
genome: hg38
datasetid: cohort-1
projectdir: cohort-bff
annotate: true
browser: true
```

```bash
bfftools vcf -i cohort.vcf.gz -p cohort.yaml
```

CLI options override [YAML settings](../reference/configuration).

</details>

Use `--no-annotate` **only for biallelic records** (one ALT each) with a compatible SnpEff `ANN` header and annotations. Include dbNSFP and ClinVar for more complete output.

```bash
bfftools vcf -i cohort.annotated.vcf.gz \
  --genome hg38 --dataset-id cohort-1 --no-annotate -o cohort-bff
```

Output: `cohort-bff/vcf/genomicVariationsVcf.json.gz`.

<details>
<summary>Build the optional offline browser</summary>

```bash
bfftools vcf -i cohort.vcf.gz \
  --genome hg38 --dataset-id cohort-1 \
  --browser -o cohort-bff-browser
```

If the BFF already exists, skip conversion and build only the browser:

```bash
bfftools browser -i cohort-bff/vcf/genomicVariationsVcf.json.gz -o browser
```

</details>

## 5. Convert SNP-Array Data

Supply a sample ID, matching assembly and annotation bundle. TSV/TXT input does not accept `--no-annotate`.

```bash
bfftools tsv \
  -i genotypes.txt.gz \
  --sample-id sample-1 \
  --genome hg19 \
  --dataset-id cohort-1 \
  -o sample-1-bff
```

## 6. Verify Annotation and Output

Annotation-enabled runs retain normalized and annotated VCF intermediates. Inspect representative ANN, dbNSFP, ClinVar, and COSMIC fields and record every database version with the run.

```bash
bfftools validate -i cohort-bff/vcf/genomicVariationsVcf.json.gz --gv-vcf
```

See the [end-to-end tutorial](../workflows/data-beaconization) for worked examples and fixes.

[Research use only](../about/disclaimer). Do not use the output alone for clinical decisions.
