---
title: Variant Browser
description: Explore BFF genomic variations locally, filter by gene or biosample and inspect the underlying JSON.
---

import useBaseUrl from '@docusaurus/useBaseUrl';

The BFFtools Browser indexes **all variants** from a BFFtools `genomicVariations` file, including LOW and MODIFIER annotations. It runs locally without a web server. The SQLite database is a review copy, not the database for a Beacon API.

:::note[Version 2.3.0]
The SQLite browser replaces the panel-only HTML report from 2.0.13. You can build it from an existing BFF file without rerunning annotation.
:::

## Open a collection

For a working example, run `bfftools demo` and open `bff-tools-demo/browser/index.html`. Choose **Open database** and select `variants.sqlite` from the same directory, or drag the database onto the page.

For a larger example, download the [CINECA chromosome 22 BFF](https://drive.google.com/file/d/1zrzjvGWkMDZBYOt8Q12SeHDseWsLkpFe/view?usp=drivesdk) (1,109,368 variants) or use your own collection. Run this command from the directory containing the file:

```bash
bfftools browser -i genomicVariationsVcf.json.gz -o browser
```

The command also accepts uncompressed JSON and JSON Lines (`.jsonl` or `.jsonl.gz`) written by BFFtools. It reads the collection once. You do not need the VCF, the annotation bundle or a new annotation run.

For a new conversion, add `--browser` to `bfftools vcf` or `bfftools tsv`, or set `browser: true` in the [parameter file](../reference/configuration). The browser is optional and disabled by default for these commands.

<figure>
  <a href={useBaseUrl('/img/bff-genomic-variations-browser.png')}>
    <img src={useBaseUrl('/img/bff-genomic-variations-browser.png')} alt="Chromosome 22 variant counts, density, filters and paginated BFFtools results" />
  </a>
  <figcaption>A 25,000-variant subset of chromosome 22 from the synthetic CINECA cohort. Summary counts cover the full collection; the table count reflects the active filters.</figcaption>
</figure>

## Find variants

In the search box above the table, type `OR4F5` for the packaged demo or `CHEK2` for the chromosome 22 example. Press **Enter** or choose a suggestion. Gene symbols are case-insensitive. The search matches every annotated gene. The **Gene** column shows the gene associated with the highest impact, so a matching variant can display a different gene.

You can also search by rsID, ClinVar ID, variant identifier or a **1-based** interval such as `22:17000000-18000000`. The table uses the original VCF position. A normalized VRS interval may differ from that position.

The histogram shows the number of records in each interval of the selected chromosome, before filtering. Select a bar to search that region. A taller bar indicates more variants, not greater read depth.

| View | Records shown |
|---|---|
| All variants | Every record, regardless of impact or panel membership |
| Panel report | HIGH or MODERATE impact with a match in at least one panel indexed at generation time |
| High impact | HIGH impact across all genes |
| ClinVar ID | Records with a ClinVar identifier, regardless of classification |

The buttons above the histogram toggle filters while keeping the selected biosample. **All variants** clears every filter. The impact shown is the highest reported for the variant. Choose an individual gene panel to include matches at **any** impact, then narrow the results with the impact filter.

Under **Filters**, enter a biosample ID to restrict the table to variants with a recorded call for that sample. These IDs come from `caseLevelData`, not a separate `biosamples` collection. Without a biosample filter, a genotype matches when at least one call has that genotype. Use **Has ClinVar ID** to require an identifier independently of the classification. A maximum gnomAD frequency excludes missing values unless **Include missing AF** is selected.

## Use your own panel

Choose **Import panel** and open a local `.lst` file. Put one gene symbol on each line. Blank lines and lines beginning with `#` are ignored.

```text title="cardiac.lst"
MYH7
MYBPC3
TNNT2
```

Imported panels apply only to the current session. They do not modify the SQLite file or the panel report. To build a database with your own panels instead of the packaged lists, put the `.lst` files in a directory and run:

```bash
bfftools browser -i genomicVariationsVcf.json.gz -o cardiac-review --panel-dir panels
```

## Inspect a record

Select a row to see molecular effects, conditions, annotations and external database links. **Sample calls** lists the recorded genotypes and any available per-sample depth. **BFF** shows the complete record, including calls from other biosamples, and lets you download it as JSON. **Page CSV** exports only the visible columns on the current page.

<figure>
  <a href={useBaseUrl('/img/bff-variant-detail-inspector.png')}>
    <img src={useBaseUrl('/img/bff-variant-detail-inspector.png')} alt="BFFtools variant inspector with molecular effects, ClinVar annotation, sample calls and a BFF tab" />
  </a>
  <figcaption>Compare the original ClinVar classification with the single Beacon clinical relevance value when both are available.</figcaption>
</figure>

:::caution[Sharing a report]
Keep `index.html`, `variants.sqlite` and `README.txt` together. The database contains full records and biosample IDs, even if the table is filtered. Treat it and any exports as sensitively as the original BFF. Opening an external database link sends the selected identifier or coordinates to that site.
:::
