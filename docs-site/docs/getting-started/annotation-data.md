---
title: Annotation Data
---

Raw VCFs and SNP arrays require these annotation stages:

| Stage | Purpose |
|---|---|
| bcftools | Normalize and split alleles against the selected FASTA |
| SnpEff | Add transcript consequences in `ANN` |
| SnpSift + dbNSFP | Add prediction scores, frequencies, gene and protein identifiers |
| SnpSift + ClinVar | Add clinical variation identifiers and interpretations |
| SnpSift + COSMIC | Add somatic catalogue annotations to the VCF |

Only biallelic VCFs with compatible SnpEff `ANN` headers and annotations can use `--no-annotate`. Keep dbNSFP and ClinVar for more complete output. COSMIC stays in the annotated VCF and provenance even when not mapped to BFF.

## Storage and Licensing

Allow at least **200 GB** for the distributed bundle, extraction, indexes, temporary files, and annotation intermediates. Production cohorts may require considerably more working space.

:::note[Third-party licenses]
BFFtools is distributed under GPLv3. Bundled tools and databases retain their own licenses. Review and comply with their terms, especially those of dbNSFP and COSMIC, before downloading or redistributing data.
:::

`r3` means **revision 3 of the annotation bundle**. It is independent of the BFFtools release and the Beacon schema version.

| Revision | Date | Status | Main change |
|---|---|---|---|
| `r1` | 2022-08 | Historical | Original annotation bundle |
| `r2` | 2025-03 | Historical | Added ARM64 support and refreshed annotation tools and databases |
| `r3` | 2026-07 | Current | Removed obsolete MongoDB utilities while retaining the annotation toolchain |

The [bfftools-data folder on Google Drive](https://drive.google.com/drive/folders/1dGSM-0F-855NjkDCkyIPCYItCF9hragT) contains the current revision. If you already have r3, set `BFF_TOOLS_DATA` to the extracted directory. No new download is needed.

## Install the Maintained Bundle

Choose a persistent directory for `databases/`, `soft/` and writable `tmp/`:

```bash
export BFF_TOOLS_DATA=/absolute/path/to/bfftools-data
bfftools install-resources
```

Use a clean directory when upgrading from r1 or r2. The installer refuses to overwrite an unversioned layout. It checks the SHA-256 manifest against the packaged digest, verifies all seven parts (`part-00` through `part-06`), extracts the archive and records the revision.

<details>
<summary>Resume a download or recover from Google Drive limits</summary>

Rerun the installer to resume an interrupted part. Completed parts are reused. For manual downloads, list the folder and individual links:

```bash
bfftools install-resources --print-links
```

Save the missing parts in `$BFF_TOOLS_DATA` and rerun `bfftools install-resources`. If a checksum fails, remove only the affected part and retry. After extraction you can remove the parts and archive. Keep the checksum manifest.

To check a manual download before extraction, run this in the directory containing the seven parts:

```bash
sha256sum -c bfftools-data-r3.tar.gz.sha256
```

</details>

## Select the Bundle

Set one environment variable to the extracted bundle root:

```bash
export BFF_TOOLS_DATA=/absolute/path/to/bfftools-data
```

BFFtools resolves the root, checks files for the selected assembly and records paths in `log.json`. SnpEff uses the local `-dataDir` with downloads disabled. No changes to `snpEff.config` are needed.

<details>
<summary>Standard directory layout and executable paths</summary>

The packaged layout is equivalent to [`bin/config.yaml`](https://github.com/CNAG-Biomedical-Informatics/bfftools/blob/main/bin/config.yaml):

```yaml
base: /bfftools-data

javabin: /usr/bin/java
hs37fasta: "{base}/databases/genomes/hs37d5.fa.gz"
hg19fasta: "{base}/databases/genomes/ucsc.hg19.fasta.gz"
hg38fasta: "{base}/databases/genomes/hg38.fa.gz"

hg19clinvar: "{base}/databases/snpeff/v5.0/hg19/clinvar_20250312.vcf.gz"
hg38clinvar: "{base}/databases/snpeff/v5.0/hg38/clinvar_20250312.vcf.gz"
hg19cosmic: "{base}/databases/snpeff/v5.0/hg19/CosmicCodingMuts.normal.hg19.vcf.gz"
hg38cosmic: "{base}/databases/snpeff/v5.0/hg38/CosmicCodingMuts.normal.hg38.vcf.gz"
hg19dbnsfp: "{base}/databases/snpeff/v5.0/hg19/dbNSFP4.1a_hg19.txt.gz"
hg38dbnsfp: "{base}/databases/snpeff/v5.0/hg38/dbNSFP4.1a_hg38.txt.gz"

snpeff: "{base}/soft/snpEff/snpEff.jar"
snpeffdata: "{base}/databases/snpeff/v5.0"
snpsift: "{base}/soft/snpEff/SnpSift.jar"
bcftools: "{base}/soft/NGSutils/bcftools-1.21-103_{arch}/bcftools"
tmpdir: "{base}/tmp"
mem: 8G
dbnsfpset: all
```

</details>

`hs37` uses its own FASTA and the configured hg19 annotation resources. Confirm that this is appropriate for the contigs and coordinates in your VCF.

`BFF_TOOLS_DATA` overrides `base` in this mapping. Use `--config` or `BFF_TOOLS_CONFIG` only for a different directory structure or site-managed executable paths.

## Run with Docker

Build or pull the annotation-capable image, then mount the bundle and expose its in-container root:

```bash
docker run --rm \
  -v "$PWD:/work" \
  -v "/absolute/path/to/bfftools-data:/bfftools-data" \
  -e BFF_TOOLS_DATA=/bfftools-data \
  manuelrueda/bfftools:2.3.0 \
  vcf -i /work/cohort.vcf.gz \
  --genome hg38 \
  --dataset-id cohort-1 \
  --annotate \
  -o /work/cohort-bff
```

## Run Directly or on HPC

Check [Java and host dependencies](installation#enable-raw-vcf-and-snp-array-annotation), then select the host-visible bundle root:

```bash
export BFF_TOOLS_DATA=/absolute/path/to/bfftools-data
bfftools vcf \
  -i cohort.vcf.gz \
  --genome hg38 \
  --dataset-id cohort-1 \
  --annotate
```

On a scheduler, request memory and temporary storage for both Java annotation and all intermediate VCF files. `mem` controls the Java heap; it is not a total-job memory limit.

## Preflight

Inspect one assembly profile without starting a pipeline:

```bash
bfftools doctor --genome hg38
```

For the standard layout, doctor verifies the `r3` marker, top-level bundle directories, Java, bcftools, SnpEff/SnpSift, FASTA, ClinVar, COSMIC, dbNSFP, and the writable temporary directory. A custom `--config` or `BFF_TOOLS_CONFIG` layout is validated from its resolved paths and does not require the standard bundle marker.

The normal `vcf` and `tsv` commands repeat the relevant preflight before creating output. A successful doctor or command preflight does not verify biological version compatibility, so record database versions and manually inspect representative ANN, dbNSFP, ClinVar, and COSMIC records after each resource update.

## Packaged Integration Test

For maintainers, `bfftools test` runs the full annotation workflow on the packaged 1000 Genomes GRCh37 chromosome 1 sample, validates the BFF and compares all 1,044 records with the reference. It requires the annotation bundle, not a separate fixture download.

<details>
<summary>Run the test and keep diagnostic output</summary>

```bash
export BFF_TOOLS_DATA=/absolute/path/to/bfftools-data
bfftools test
```

Successful runs remove temporary output. To keep it:

```bash
bfftools test --output-dir annotation-integration-review --verbose
```

Use `--data-dir DIR` instead of `BFF_TOOLS_DATA` or `--no-color`, `NO_COLOR=1` or `ANSI_COLORS_DISABLED=1` for plain logs.

</details>

The [full CINECA chromosome 22 test](../reference/validation-and-reproducibility#full-cineca-release-fixture) is separate. `bfftools test` does not download or run it.
