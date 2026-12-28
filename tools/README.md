# Maintainer checks

## Full CINECA chr22 VCF parity

The full input is kept outside Git. Set `PERL_CONVERTER` to a separate
checkout with the ClinVar ID and genomic HGVS fixes. The pre-migration
converter and May 2025 output predate those corrections.

```bash
SOURCE=/path/to/chr22.Test.1000G.phase3.joint.norm.ann.dbnsfp.clinvar.cosmic.vcf.gz
PERL_CONVERTER=../perl_beacon2-cbi-tools/lib/internal/complete/vcf2bff.pl
mkdir -p build/parity
cpanm --notest JSON::XS Path::Tiny YAML::XS PerlIO::gzip \
  Data::Structure::Util List::MoreUtils

TMPDIR="$PWD/build/parity" PYTHONPATH=src python3 tools/compare_vcf_converters.py \
  --perl-converter "$PERL_CONVERTER" --fixture "$SOURCE"
```

The command runs both converters independently, streams their BFF output, and
reports the first unequal record. It ignores only run-specific `_info.vcf2bff`
provenance and normalizes the two arrays whose order varied with Perl hash
seeding.

A direct `sha256sum` is a useful fast gate only when the compared artifacts are
expected to be byte-for-byte deterministic. The Perl and Python gzip streams
can differ in compression details, provenance, and order-insensitive arrays, so
the migration gate must use the semantic comparator. After the Python output
becomes the sole golden artifact, retain its SHA-256 checksum for exact
regression checks and run the comparator only when a checksum differs and a
record-level diagnosis is needed.

## Validator golden output

The CINECA tests regenerate both sets of six collections, compare the 2.0.0
output byte-for-byte with the original Perl output, and check that all
measurements survive the migration to 2.3.0:

```bash
pytest -q tests/test_validator.py -k cineca
```
