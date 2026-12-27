# `bfftools`

`bin/bfftools` runs the CLI from this checkout. `bin/bff-tools` remains available for existing scripts. Both are regular executable files that call the same Python entry point as the installed commands.

```bash
bin/bfftools --help
bin/bfftools validate --help
bin/bfftools vcf --help
bin/bfftools tsv --help
bin/bfftools install-resources --help
bin/bfftools test --help
```

The public workflows are:

- `validate`: validate XLSX or JSON metadata and write BFF collections;
- `vcf`: convert VCF input into BFF `genomicVariations`;
- `tsv`: convert supported SNP-array text input through VCF into BFF.
- `install-resources`: download, verify, assemble, and extract the annotation bundle.
- `test`: run the developer annotation integration and BFF-parity test.

Conversion parameters can be supplied in YAML with `-p`, directly on the command line, or through defaults. CLI values take precedence. Annotation is enabled by default. Use `--no-annotate` only for VCF input that already has a compatible SnpEff `ANN` header and annotations; TSV input always requires annotation.

See the [CLI documentation](../docs-site/docs/reference/cli.md) for options and examples.
