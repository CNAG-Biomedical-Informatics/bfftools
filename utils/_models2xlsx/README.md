# Beacon v2 models to XLSX

This repository-only developer utility regenerates the metadata workbook from
the seven dereferenced Beacon v2 schemas shipped with BFFtools. It is
not installed by the Python wheel or copied into the container images.

Run it from any directory after installing the project dependencies:

```bash
utils/_models2xlsx/defaultSchema2xlsx.sh
```

By default it writes `Beacon-v2-Models_template.xlsx` and the intermediate CSV
headers inside this directory. Use `--output`, `--csv-dir`, or `--no-csv` to
change that behavior:

```bash
utils/_models2xlsx/defaultSchema2xlsx.sh \
  --output /tmp/Beacon-v2-Models_template.xlsx \
  --no-csv
```

The source schemas default to the version selected by
`src/bff_tools/schemas/CURRENT`. Versioned, dereferenced schema sets are stored
under `src/bff_tools/schemas/vX.Y.Z`; an alternate schema set can be supplied
with `--schema-dir`.

The shell script runs `models2xlsx.py`. The 2.3.0 template puts required
fields first and keeps nested arrays and alternative structures in JSON cells.
The generator includes an `info` column and the cohort and dataset membership
columns used by BFFtools. Tests check the generated headers against the blank
workbook exported by `bfftools validate --template-out`.

Use `--schema-dir src/bff_tools/schemas/v2.0.0` for the original header layout.
Only the optional 2.0.0 regression test runs `test/parse_defaultSchema.pl`
when Perl, `JSON::XS` and `Path::Tiny` are installed. Neither workbook generation
nor validation requires Perl.

Review the generated workbook before replacing the packaged copy in
`src/bff_tools/resources/`. Run `tests/test_models2xlsx.py` and
`tests/test_validator.py` after any template change.
