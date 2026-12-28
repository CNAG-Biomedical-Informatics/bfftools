# CINECA Synthetic Cohort EUROPE UK1

The [CINECA_synthetic_cohort_EUROPE_UK1](https://www.cineca-project.eu/cineca-synthetic-datasets) dataset provides a worked example and regression tests for BFFtools.

The dataset is part of a [study](https://ega-archive.org/studies/EGAS00001002472) consisting of two datasets.

## Dataset description (EGAD00001006673):
The dataset consists of 2504 samples which have genetic data (low coverage WGS) based on [1000 Genomes](https://www.nature.com/articles/nature15393) data (phase3 and Geuvadis), and 76 synthetic subject attributes and phenotypic data derived from UKBiobank. The purpose of this dataset is to aid development of technical implementations for cohort data discovery, harmonization, access, and federated analysis. In support of FAIRness in data sharing, this dataset is made freely available under the Creative Commons Licence (CC-BY). Please ensure this preamble is included with this dataset and that the CINECA project (funding: EC H2020 grant 825775) is acknowledged.

The dataset `EGAD00001006673` was downloaded from the EGA, please see the full description [here](https://ega-archive.org/datasets/EGAD00001006673). Please contact `helpdesk@ega-archive.org` should you want get access to the whole dataset.

A [raw file](./uk1.tsv) with phenoclinic data was gently donated to us from our CINECA-EU partners. 

 
### Notes about column mapping
* `individualId` was taken from the column "Subject Id" (e.g., HG00096) in the [raw data](./uk1.tsv), which in this particular dataset also matches the `biosampleId` in the `VCF`. An alternative way of labelling `individualId` would be by using the column "eid" (e.g., fake1) (not used).

* Note that some terms/variables related to `analyses` and `runs` were not present, nor they could be easily extracted (and matched to samples) from [1000 Genomes phase 3 release](https://www.internationalgenome.org/data-portal/data-collection/phase-3). Thus, some ids (e.g., `runId`, `analysisId`) were created _ad hoc_ for demonstration purposes.

### Files included:

* `uk1.tsv` - Raw file with the metadata/phenoclinic data for 2504 fake individuals.
* `current/Beacon-v2-Models_CINECA_UK1.xlsx` - Workbook for the currently supported schema version (INPUT).
* `current/bff/*.json` - Collections generated from that workbook (OUTPUT).
* `Beacon-v2-Models_CINECA_UK1.xlsx` and `bff` - Compatibility aliases into `current`.

The [original workbook preparation scripts](https://github.com/CNAG-Biomedical-Informatics/bfftools/tree/0ddabd1f6116af8a3a41ca8067e053831b6322df/CINECA_synthetic_cohort_EUROPE_UK1/scripts) are specific to the column layout of `uk1.tsv`.

### Schema versions

[`current/`](./current/) mirrors [`versions/v2.3.0/`](./versions/v2.3.0/), the
default for BFFtools. It is a real directory so the files can be browsed on
GitHub. The top-level workbook and `bff` are compatibility symlinks into it.
The original publication snapshot remains unchanged in
[`versions/v2.0.0/`](./versions/v2.0.0/). Each manifest records SHA-256
checksums for the workbook and its six BFF collections.

The 2.3.0 workbook uses `individuals.measurements` instead of `measures` and
stores each quantity directly in `measurementValue`. All 7,512 measurements
are preserved. The dataset's `info.beacon.version` identifies the new schema.

From this directory, rebuild either set of 10,018 metadata records:

```bash
../bin/bfftools validate -i current/Beacon-v2-Models_CINECA_UK1.xlsx -o bff-2.3.0
../bin/bfftools validate --schema-version 2.0.0 \
  -i versions/v2.0.0/Beacon-v2-Models_CINECA_UK1.xlsx -o bff-2.0.0
```

## External Files (Google Drive Downloads)

#### INPUT

- **VCF file:** `chr22.Test.1000G.phase3.joint.vcf.gz` - Whole Genome Sequencing (WGS) data for chromosome 22.
  - [Link to VCF file](https://drive.google.com/file/d/1lcsl87cp3zr6iOlm3VR1QaU_58maX3Z4/view?usp=sharing)
  - [Link to VCF index (.tbi)](https://drive.google.com/file/d/1fkFAmc9iODFgxB0-L6UyS2MAl8YRhuG9/view?usp=sharing)

- **Parameter file:** Use the following YAML configuration and save it as `param.yaml`:

```yaml
genome: hs37
annotate: true
browser: false
datasetid: CINECA_synthetic_cohort_EUROPE_UK1
projectdir: cineca_uk1
```

- **Annotate and convert the VCF:**

```bash
../bin/bfftools vcf \
  -i chr22.Test.1000G.phase3.joint.vcf.gz \
  -p param.yaml \
  -c ../bin/config.yaml \
  -t 4
```

#### OUTPUT

The [BFFtools 2.3.0 reference output](https://drive.google.com/file/d/1zrzjvGWkMDZBYOt8Q12SeHDseWsLkpFe/view?usp=sharing) contains **1,109,368 VRS Alleles** from 2,504 samples (GRCh37/hs37d5). Download `genomicVariationsVcf.json.gz` to [explore the variants offline](https://cnag-biomedical-informatics.github.io/bfftools/docs/workflows/variant-browser/) without rerunning annotation.

Use [`SHA256SUMS`](https://drive.google.com/file/d/1lLIJxQtnzJBbWpAZZrXPU9vDWJvEurbW/view?usp=drivesdk) in the [download folder](https://drive.google.com/drive/folders/1_B30lOZKndJQZPW4Wza3ho-xGsekH4fM) to verify the downloaded files. To check a new conversion, follow the [validation and comparison commands](https://cnag-biomedical-informatics.github.io/bfftools/docs/reference/validation-and-reproducibility/#full-cineca-release-fixture).

The workbook and its six BFF collections are committed as a 10,018-record validator parity dataset. The complete chr22 VCF is a local release-acceptance input because it is too large for Git and is not included in the PyPI distribution.
