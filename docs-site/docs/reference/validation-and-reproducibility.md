---
title: Validation and Trust
---

Schema validation is necessary, but it is not evidence that a dataset is biologically correct or clinically suitable.

## What Validation Establishes

With XLSX input, `bfftools validate` first builds BFF JSON collections from the populated worksheets and writes each collection that passes validation. With JSON input, it validates existing collections without rewriting them. Both paths check every entity against the packaged dereferenced Beacon v2 schema and catch missing required properties, incompatible JSON types, malformed ontology structures, invalid enumerations, and other structural constraints.

The tests rebuild all 10,018 records from each version of the CINECA synthetic workbook. All six collections must match their versioned reference files byte-for-byte. The tests also check that the migration preserves all 7,512 measurements.

## Schema Versions

**Beacon 2.3.0** is the default for metadata and genomic variations. The exported workbook uses 2.3.0. For an existing **2.0.0** workbook or collection, select the matching schema:

```bash
bfftools validate --schema-version 2.0.0 -i metadata.xlsx -o bff-2.0.0
bfftools validate --schema-version 2.0.0 -i individuals.json
```

The command prints the selected version. Selecting a schema does not migrate records or change the default for future runs.

:::warning[Moving individual measurements to 2.3.0]
Rename `measures` to `measurements` and change workbook headers from `measures_...` to `measurements_...`. For a numeric result, put `value` and `unit` directly in `measurementValue`, without the old `quantity` wrapper. See the [workbook example](../workflows/data-beaconization#1-prepare-metadata).

Beacon 2.3.0 permits extra fields. BFFtools warns when it finds `individuals.measures` because those values are **not checked** by the 2.3.0 schema.
:::

Each packaged schema version has a manifest with its source revision and SHA-256 checksums. The CINECA [current workbook and BFF files](https://github.com/CNAG-Biomedical-Informatics/bfftools/tree/main/CINECA_synthetic_cohort_EUROPE_UK1/current) mirror 2.3.0. The original workbook and BFF files remain under `versions/v2.0.0/`.

For custom dereferenced schemas, use `--schema-dir` instead of `--schema-version`:

```bash
bfftools validate -i individuals.json \
  --schema-dir /path/to/schemas/v2.3.0
```

### Schema Self-validation

Normal validation checks BFF records against the selected schema. Schema maintainers can additionally verify that each selected schema itself conforms to its declared JSON Schema dialect:

```bash
bfftools validate --check-schema
```

Used alone, the command checks all seven schemas. Add `--schema-dir DIR` to inspect another dereferenced registry, or combine `--check-schema` with `--input` to check only the selected collection schemas before validating their records. This replaces the former Perl validator's debug-only self-check. The Python implementation uses the official meta-schema bundled with `jsonschema`, requires no network access for the packaged dereferenced schemas, and reports the exact schema path when a keyword is malformed. The packaged schema registry is also self-validated in the test suite.

## What Validation Does Not Establish

Validation does not prove that:

- identifiers refer to the intended individuals or samples;
- ontology terms are current or scientifically appropriate;
- sex labels, disease labels, and code labels match the newest ontology release;
- coordinates use the claimed assembly;
- annotation databases are current;
- a variant interpretation is clinically valid.

The serializer does not silently capitalize labels or replace ontology codes. For example, source labels such as `male` and `female` remain unchanged even when an ontology browser displays different capitalization.

## Workbook Semantics

Spreadsheet values are converted before JSON serialization:

- number-like strings become JSON numbers;
- `true` and `false` become JSON booleans;
- JSON-looking array/object values are decoded;
- empty cells are omitted;
- unknown properties are retained when allowed by the schema.

This numeric coercion is important because JSON serializers preserve stored types; a spreadsheet value intended as a number must not become a quoted JSON string.

## Schema Ambiguity

Beacon schemas can contain `oneOf` alternatives that overlap for a particular structure. A measurement object that satisfies more than one branch is invalid under `oneOf`, even if each branch is independently sensible. Resolve the structure in the source workbook rather than suppressing the issue.

Use `--ignore-validation` only to inspect generated JSON during correction. A successful write under that option is not a validation pass.

## Variant Regression Coverage

There are two intentionally separate checks:

| Check | Input | How it runs | Purpose |
|---|---|---|---|
| Packaged compact integration | GRCh37 chromosome 1 fixture included with the application | `bfftools test` runs every stage and compares 1,044 emitted records automatically | Fast bundle and installation check |
| Full CINECA release gate | GRCh37/hs37d5 chromosome 22 fixture downloaded separately | `bfftools vcf`, `bfftools validate`, then `bfftools compare` | Release-scale parity and performance check |

Both checks require the external annotation bundle. Only the compact fixture and its expected output are packaged with the application. `bfftools test` never selects or downloads the full chromosome 22 data.

Normal CI also compares the Python converter with the versioned, fully annotated compact 1000 Genomes reference output without running the external annotation tools.

The separate CINECA chromosome 22 release run additionally covers 2,504 samples and:

- SnpEff ANN impacts and multiple transcripts;
- dense dbNSFP values;
- ClinVar and pathogenic ClinVar records;
- COSMIC annotations;
- SNVs, nucleotide indels, and symbolic copy-number alleles;
- missing and homozygous-alternate genotypes.

The complete external chr22 source contains 1,103,547 raw records, which become 1,110,240 records after normalization, and remains the final scalability and parity gate. It is read from external storage and is not stored in Git.

### Full CINECA Release Fixture

Maintainers can download the release-scale files from the public Google Drive folder [`beacon2-cbi-tools-data/CINECA_synthetic_cohort_EUROPE_UK1/vcf/`](https://drive.google.com/drive/folders/1_B30lOZKndJQZPW4Wza3ho-xGsekH4fM):

- `chr22.Test.1000G.phase3.joint.vcf.gz`: raw GRCh37/hs37d5 chromosome 22 input using contig `22`;
- `chr22.Test.1000G.phase3.joint.vcf.gz.tbi`: tabix index;
- `genomicVariationsVcf.json.gz`: versioned BFF reference output.

These are developer and release-validation assets. They are not included in the repository or annotation bundle archive, and `bfftools install-resources` does not download them.

The historical reference uses LegacyVariation, as does the comparison in `bfftools test`. Use `--variation-format legacy` for parity. For a new VRS run, omit that option and `--schema-version 2.0.0` and do not compare against the historical file. Set `FIXTURE` to the directory containing all three downloaded files and choose a new `OUTPUT` directory for each run:

:::warning[Do not use plain `diff`]
Do not compare the `.json.gz` files with `diff` or compare their SHA-256 checksums as the parity test. Compression metadata, JSON key order, run-specific provenance, and two order-insensitive arrays can differ even when the BFF records are equivalent. Use `bfftools compare`, which performs a streamed semantic comparison and reports the first record and JSON path that differ.
:::

```bash
cd /path/to/bfftools

export BFF_TOOLS_DATA=/absolute/path/to/beacon2-cbi-tools-data
FIXTURE=/absolute/path/to/CINECA_synthetic_cohort_EUROPE_UK1/vcf
OUTPUT=/absolute/path/to/cineca-chr22-acceptance

bfftools vcf \
  --input "$FIXTURE/chr22.Test.1000G.phase3.joint.vcf.gz" \
  --genome hs37 \
  --variation-format legacy \
  --dataset-id CINECA_synthetic_cohort_EUROPE_UK1 \
  --annotate \
  --no-browser \
  --threads 6 \
  --verbose \
  --project-dir "$OUTPUT"

bfftools validate \
  --input "$OUTPUT/vcf/genomicVariationsVcf.json.gz" \
  --schema-version 2.0.0 \
  --gv-vcf

bfftools compare \
  --expected "$FIXTURE/genomicVariationsVcf.json.gz" \
  --actual "$OUTPUT/vcf/genomicVariationsVcf.json.gz"
```

The first command uses BFFtools for normalization, SnpEff, dbNSFP, ClinVar, COSMIC, and VCF-to-BFF conversion. The second validates every generated record against the packaged schema. The final helper compares every expected and observed BFF record while keeping memory bounded to one record from each file. Success ends with `Semantic parity passed for 1109368 record(s)`.

This explicit sequence prevents the costly release-scale run from being triggered accidentally by `bfftools test`. Use the annotation-bundle revision associated with the reference output; database-version changes can legitimately alter annotations and must be assessed before replacing that output.

### Developer Note: VRS Conversion

We chose a single pass: build simple SNV alleles directly
and use [VRS-Python](https://github.com/ga4gh/vrs-python) to normalize the other
alleles against the indexed FASTA. The prototype timings below exclude FASTA indexing and refget accession calculation.

We sampled 30,000 annotated CINECA chr22 records across six regions.
All three approaches produced identical BFF records after skipping 21 symbolic
alleles. Times are medians of three conversion runs with `ga4gh.vrs` 2.4.0a6,
excluding annotation and identifier generation.

| Approach | Elapsed time |
|---|---:|
| Normalize every allele with VRS-Python | 3.60 s |
| Single pass with direct SNV mapping | 2.81 s |
| Normalize in a second process and merge by original VCF allele | 2.72 s |

The merge saved 0.09 s over the single pass on this sample. It required a
second VCF reader and matching by assembly, contig, position, REF and ALT
because either reader can skip records. Row numbers alone are unreliable.

We also tested [VRS-Python PR #690](https://github.com/ga4gh/vrs-python/pull/690)
at [`83550c8`](https://github.com/ga4gh/vrs-python/commit/83550c8bb5b283686caa63bb72bf14036caf6573).
It corrected the repeat unit for 34 insertions under VRS 2.1, changing only
those 34 allele IDs. Both versions passed schema validation. Until a release
includes the fix, BFFtools reduces the repeat unit for reference-derived
insertions to its shortest period after normalization. The resulting 29,979
alleles matched the patched implementation. Recheck these cases before
removing the correction or upgrading the dependency.

## Release Checklist

Before handing data to a Beacon deployment, retain and review:

| Evidence | Check |
|---|---|
| Source checksums | Inputs are exactly the files that were approved |
| Schema result | Every collection exits successfully without ignored issues |
| Assembly | Genome label, contigs, FASTA, and coordinates agree |
| Counts | Samples, variants, and metadata entities match expectations |
| Spot checks | Representative genotypes and annotations match the source VCF |
| Resource versions | SnpEff, dbNSFP, ClinVar, COSMIC, and FASTA versions are recorded |
| Run provenance | Parameter YAML, configuration, `log.json`, and stage logs are retained |
| Privacy review | Outputs and logs contain no unintended identifying information |

VCF migration acceptance requires equal BFF data after removing run-specific provenance and normalizing only two explicitly order-insensitive arrays. No biological or schema field is excluded.
