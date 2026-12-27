---
title: Outputs
---

## Metadata Conversion and Validation

An XLSX conversion and validation run writes one JSON array per selected worksheet:

```text
bff/
├── analyses.json
├── biosamples.json
├── cohorts.json
├── datasets.json
├── individuals.json
└── runs.json
```

Keys are sorted and formatting is deterministic. The collections reproduce the former Perl validator output byte-for-byte.

## VCF Conversion

A conversion run creates a new project directory:

```text
cohort-bff/
├── log.json
├── vcf/
│   ├── genomicVariationsVcf.json.gz
│   ├── run_vcf2bff.sh
│   └── run_vcf2bff.log
└── browser/
    ├── <run-id>.html
    └── run_bff2html.log
```

The `browser/` directory exists only when browser generation is enabled. Annotation-enabled runs also retain normalization and annotation intermediates in `vcf/`.

## `genomicVariationsVcf.json.gz`

This is a compressed JSON array formatted with one BFF record per line. The layout allows `bfftools validate --gv-vcf` and the standalone report generator to process large collections incrementally.

With `--jsonl` or `jsonl: true`, the converter instead writes `genomicVariationsVcf.jsonl.gz`. Each line is an independent JSON document, without surrounding array delimiters or trailing commas. This format is convenient for streaming imports; the standard JSON array remains the default for interoperability.

Records may contain:

- variant identifiers and a VRS Allele or LegacyVariation;
- coordinates and assembly metadata;
- per-sample `caseLevelData`;
- quality values and filters;
- molecular attributes from ANN/dbNSFP;
- clinical interpretations from ClinVar when present;
- converter provenance under `_info`.

Extra fields such as `assemblyId`, `QUAL`, and `FILTER` are retained because the Beacon schemas permit additional properties and they are useful for downstream inspection.

:::note Why cohort INFO/DP is not retained

VCF `INFO/DP` is aggregate site depth across samples. In a multisample cohort it scales with cohort size and callability, can have caller-specific semantics, and does not describe read support in variant carriers. BFFtools therefore does not map `INFO/DP`. When the VCF provides per-sample `FORMAT/DP`, that clinically more useful value is retained as `caseLevelData[].depth`.

:::

## Variation Format

`bfftools vcf` and `bfftools tsv` write a [VRS 2.1.1](https://github.com/ga4gh/vrs/releases/tag/2.1.1)
`Allele` in each BFF record's `variation` field by default. The collection
remains BFF. Pass `--variation-format legacy` for consumers that read
`variation.referenceBases` and `variation.alternateBases` directly.

Annotation uses the configured FASTA for VRS normalization. For an already
annotated biallelic VCF, supply the matching indexed FASTA without running
annotation again:

```bash
bfftools vcf -i annotated.vcf.gz --genome hs37 --no-annotate \
  --reference /path/to/hs37d5.fa.gz -o cohort-bff
bfftools validate --gv-vcf -i cohort-bff/vcf/genomicVariationsVcf.json.gz
```

With `--no-annotate` and no FASTA, the converter uses packaged refget
accessions for chromosomes 1-22, X, Y and MT of the selected profile.
It trims shared bases but cannot check REF or fully normalize repeats.
Choose the exact profile: even `hg19` and `hs37` differ on some contigs.
For other sequences, supply the matching FASTA. The converter does not emit
computed GA4GH allele IDs.

In VRS mode, duplicate dbNSFP ClinVar IDs are collapsed. When an annotation
lists distinct ClinVar IDs, they are retained in `variantAlternativeIds`
instead of combining them in the single-valued `clinvarVariantId`.

VRS coordinates are zero-based and half-open. Normalizing an indel can
change its interval. The browser uses the original VCF anchor and alleles
in `_position` for display and database links.

## Reproducibility Files

`log.json` records resolved arguments, parameters, and non-secret configuration. Generated shell scripts capture the exact stage commands. Paths and host details can vary between runs; the biological BFF content should remain semantically stable.

Do not publish logs before checking them for local paths or operational metadata that your project considers sensitive.

## Serving the Data

`bfftools` stops at portable BFF files. See [MongoDB Import](./mongodb.md) for repeatable loading commands, the legacy wildcard indexes, and links to complete Beacon server implementations.
