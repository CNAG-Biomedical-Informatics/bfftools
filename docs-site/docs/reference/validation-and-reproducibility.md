---
title: Validation and Trust
---

`bfftools validate` converts populated Excel sheets to BFF and writes each collection that passes validation. For existing JSON, it checks records without rewriting them.

A pass confirms that the data matches the schema, not that sample identities, ontology terms, genome coordinates or clinical interpretations are correct. Output written with `--ignore-validation` is for diagnosis only.

## Schema Versions

The default schema and workbook use **Beacon 2.3.0**. For 2.0.0 data, select the matching schema. This does not migrate records.

```bash
bfftools validate --schema-version 2.0.0 -i metadata.xlsx -o bff-2.0.0
bfftools validate --schema-version 2.0.0 -i individuals.json
```

:::warning[Moving measurements to 2.3.0]
Rename `measures` to `measurements` and update workbook headers from `measures_...` to `measurements_...`. Put `value` and `unit` directly in `measurementValue`, without the `quantity` wrapper. See the [workbook example](../workflows/data-beaconization#1-prepare-metadata).

Beacon 2.3.0 permits extra fields. BFFtools warns about `individuals.measures` because the schema **does not validate** those values.
:::

### Schema Self-validation

`bfftools validate --check-schema` checks all seven packaged schemas offline. With `--input`, it checks only the relevant schemas before validating the records. For custom dereferenced schemas, use `--schema-dir DIR` instead of `--schema-version`.

## Release Checklist

- Check sample IDs, ontology codes, assembly, contigs and representative genotypes against the source.
- Validate every collection and reconcile record counts. Review [validation errors](../troubleshooting/faq) before release.
- Keep input checksums, resource versions, YAML files, `log.json` and stage logs. Check for identifying information before sharing.

## Reproducibility

The [CINECA workbook tests](https://github.com/CNAG-Biomedical-Informatics/bfftools/tree/main/CINECA_synthetic_cohort_EUROPE_UK1/current) compare all six collections byte-for-byte for each schema version (10,018 records). The migration preserves all 7,512 measurements.

For annotation, [`bfftools test`](../getting-started/annotation-data#packaged-integration-test) automatically checks 1,044 variants from the packaged chromosome 1 sample. It does **not** download or run chromosome 22.

### Full CINECA Release Fixture

To reproduce the GRCh37/hs37d5 run for 2,504 samples, download the [chr22 VCF and tabix index](https://drive.google.com/drive/folders/1_B30lOZKndJQZPW4Wza3ho-xGsekH4fM), [reference BFF](https://drive.google.com/file/d/1zrzjvGWkMDZBYOt8Q12SeHDseWsLkpFe/view?usp=drivesdk) and [SHA256SUMS](https://drive.google.com/file/d/1lLIJxQtnzJBbWpAZZrXPU9vDWJvEurbW/view?usp=drivesdk) into one directory. These files are separate from the r3 annotation bundle.

<details>
<summary>Verify downloads, convert, validate and compare</summary>

Use the r3 bundle and a new output directory. The reference uses BFFtools 2.3.0 with default VRS output.

```bash
export BFF_TOOLS_DATA=/absolute/path/to/bfftools-data
FIXTURE=/absolute/path/to/CINECA_synthetic_cohort_EUROPE_UK1/vcf
OUTPUT=/absolute/path/to/cineca-chr22-acceptance

(cd "$FIXTURE" && sha256sum --check SHA256SUMS)

bfftools vcf \
  --input "$FIXTURE/chr22.Test.1000G.phase3.joint.vcf.gz" \
  --genome hs37 \
  --dataset-id CINECA_synthetic_cohort_EUROPE_UK1 \
  --annotate \
  --no-browser \
  --threads 6 \
  --verbose \
  --project-dir "$OUTPUT"

bfftools validate \
  --input "$OUTPUT/vcf/genomicVariationsVcf.json.gz" \
  --schema-version 2.3.0 \
  --gv-vcf

bfftools compare \
  --expected "$FIXTURE/genomicVariationsVcf.json.gz" \
  --actual "$OUTPUT/vcf/genomicVariationsVcf.json.gz"
```

Expect 1,103,547 raw records, 1,110,240 after normalization and `Semantic parity passed for 1109368 record(s)` after conversion.

</details>

Use SHA-256 for downloads, not for comparing new runs. Unlike `diff`, `bfftools compare` ignores compression, JSON key order, run-specific `_info.vcf2bff` and ordering within `variantAlternativeIds` and `clinicalInterpretations`. It reports the first differing record and JSON path.

<details>
<summary>Developer note: VRS conversion</summary>

BFFtools maps SNVs directly and normalizes other alleles with [VRS-Python](https://github.com/ga4gh/vrs-python) and an indexed FASTA. On 30,000 annotated chr22 records, a second pass and merge saved only 0.09 s (2.72 vs 2.81 s) and required matching by assembly, contig, position, REF and ALT. Both approaches produced identical results after skipping 21 symbolic alleles.

BFFtools uses the shortest repeat unit for reference-derived insertions. Before removing this correction, recheck the 34 affected insertions against [VRS-Python #690](https://github.com/ga4gh/vrs-python/pull/690). Both representations passed schema validation despite different allele IDs.

</details>
