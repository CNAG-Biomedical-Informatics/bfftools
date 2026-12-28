---
title: Overview
---

import useBaseUrl from '@docusaurus/useBaseUrl';

**BFFtools** converts metadata and genomic variants into Beacon Friendly Format (BFF) collections for **Beacon 2.3.0**. You can validate and inspect the files locally. Storage and the Beacon API are separate.

For existing Beacon 2.0.0 collections, use [`bfftools validate --schema-version 2.0.0`](reference/validation-and-reproducibility.md#schema-versions).

Run the [packaged demo](getting-started/quick-start.md) without external resources, or follow the [end-to-end tutorial](workflows/data-beaconization.mdx) with your own data.

<figure>
  <a href={useBaseUrl('/img/beaconization-workflow.svg')}>
    <img
      src={useBaseUrl('/img/beaconization-workflow.svg')}
      alt="XLSX and JSON metadata, VCF and SNP arrays pass through BFFtools to produce BFF collections for review or deployment. Open the full-size diagram."
    />
  </a>
  <figcaption>BFFtools produces the files on the left. The Beacon implementation on the right determines how to store and serve them.</figcaption>
</figure>

## Core Commands

| Command | Use it for |
|---|---|
| `bfftools doctor` | Check installed capabilities and annotation-resource readiness without running a pipeline |
| `bfftools demo` | Verify an installation and inspect generated BFF without external annotation resources |
| `bfftools validate` | Build and validate BFF metadata from XLSX, or validate existing BFF JSON |
| `bfftools vcf` | Convert a VCF or VCF.gz file into BFF `genomicVariations` |
| `bfftools tsv` | Convert supported SNP-array text data through VCF into BFF |
| `bfftools browser` | Inspect an existing `genomicVariations` collection locally without running annotation again |

Raw VCF and SNP-array workflows require the [full annotation data](getting-started/annotation-data.md) to add ANN, dbNSFP, ClinVar, and COSMIC fields before conversion. Annotation is enabled by default. Use `--no-annotate` only for a VCF that already contains a compatible SnpEff `ANN` header and annotations.

## Working with BFF

- [Supported data](reference/supported-data.md): check file formats, reference assemblies and required annotations.
- [GRCh38 example](examples/hg38.mdx): reproduce a run with a 1000 Genomes chromosome 22 subset.
- [Variant browser](workflows/variant-browser.md): filter a cohort or inspect a single record.
- [Validation and reproducibility](reference/validation-and-reproducibility.md): check provenance and biological assumptions.
- [FAQ](troubleshooting/faq.md): resolve failed conversions or validation errors.

:::warning[Research use]
The toolkit prepares and validates data structures. It does not establish clinical validity and must not be used by itself for medical decisions.
:::
