# CINECA Synthetic Cohort EUROPE UK1

## Metadata

Run from this directory to rebuild the [six BFF collections](./current/bff/) (10,018 records) from the [Beacon 2.3.0 workbook](./current/Beacon-v2-Models_CINECA_UK1.xlsx):

```bash
bfftools validate -i current/Beacon-v2-Models_CINECA_UK1.xlsx -o bff-output
```

`Subject Id` in [uk1.tsv](./uk1.tsv) matches the VCF sample ID. Run and analysis IDs are illustrative.
For the [original workbook](./versions/v2.0.0/), use `--schema-version 2.0.0`.

## Chromosome 22 (GRCh37/hs37d5)

[VCF](https://drive.google.com/file/d/1lcsl87cp3zr6iOlm3VR1QaU_58maX3Z4/view?usp=sharing) &middot;[Tabix index](https://drive.google.com/file/d/1fkFAmc9iODFgxB0-L6UyS2MAl8YRhuG9/view?usp=sharing) &middot;[BFF](https://drive.google.com/file/d/1zrzjvGWkMDZBYOt8Q12SeHDseWsLkpFe/view?usp=sharing) &middot;[SHA256SUMS](https://drive.google.com/file/d/1lLIJxQtnzJBbWpAZZrXPU9vDWJvEurbW/view?usp=drivesdk)

[Browse the 1,109,368 VRS Alleles offline](https://cnag-biomedical-informatics.github.io/bfftools/docs/workflows/variant-browser/) or [reproduce and compare the conversion](https://cnag-biomedical-informatics.github.io/bfftools/docs/reference/validation-and-reproducibility/#full-cineca-release-fixture).

## Dataset and attribution

[CINECA](https://www.cineca-project.eu/cineca-synthetic-datasets) &middot;[EGA study EGAS00001002472](https://ega-archive.org/studies/EGAS00001002472) &middot;[Dataset EGAD00001006673](https://ega-archive.org/datasets/EGAD00001006673)

The dataset consists of 2504 samples which have genetic data (low coverage WGS) based on [1000 Genomes](https://www.nature.com/articles/nature15393) data (phase3 and Geuvadis), and 76 synthetic subject attributes and phenotypic data derived from UKBiobank. The purpose of this dataset is to aid development of technical implementations for cohort data discovery, harmonization, access, and federated analysis. In support of FAIRness in data sharing, this dataset is made freely available under the Creative Commons Licence (CC-BY). Please ensure this preamble is included with this dataset and that the CINECA project (funding: EC H2020 grant 825775) is acknowledged.
