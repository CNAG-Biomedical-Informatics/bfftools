# Packaged Annotation Integration Fixture

This directory contains the compact GRCh37/hs37 fixture used by
`bfftools test` and by the VCF conversion regression tests.

- `test_1000G.vcf.gz` is an unannotated 1000 Genomes Phase 3 chromosome 1
  subset.
- `param.yaml` selects the historical b37 annotation profile.
- `test_1000G.norm.ann.dbnsfp.clinvar.cosmic.vcf.gz` is the fully annotated
  converter fixture.
- `genomicVariationsVcf.json.gz` is the corrected Perl reference output. None
  of these 1,044 variants has a direct ClinVar genomic HGVS annotation.
  SHA-256: `ac6da3e05d32b42fb2e820f7bb8cf63e1914d47de7e85422057328677bbeec1e`.

The full CINECA chromosome 22 acceptance input remains outside Git.
