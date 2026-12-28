# Legacy Pathogenic VCF Regression Fixture

This compact fixture preserves the production BFF regression case that was
previously exercised by `pipeline/internal/complete/t/03-vcf2bff.t`.

The fully annotated `test_pathogenic.vcf.gz` comes from revision
`8c132350a97fe5fb65e4f9b1537ce168c81594a5`. The corrected Perl converter
generated `genomicVariationsVcf.json.gz` using the assembly-specific ClinVar
HGVS. Five records previously used GRCh38 descriptions for GRCh37 variants.

The Python regression test converts all 15 records with the original test
parameters and performs the same type-sensitive semantic comparison used by
the larger migration fixtures. Run it with:

```bash
python -m unittest \
  tests.test_vcf_conversion.VcfConversionTests.test_legacy_pathogenic_fixture_matches_perl_and_schema \
  -v
```

The obsolete developer-only `json` and `bff-pretty` outputs have deliberately
not been restored.

## Checksums

```text
438c3465cd18822742e3f820b96a3eb4e86d9f222ab89a7a7a4a799868f5163b  test_pathogenic.vcf.gz
b7466494187c0164800f433dfaa76a19e9a422170cbaf8ae9e6ee7c8149461e3  genomicVariationsVcf.json.gz
```
