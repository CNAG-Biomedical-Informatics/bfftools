import Link from '@docusaurus/Link';
import useBaseUrl from '@docusaurus/useBaseUrl';
import Layout from '@theme/Layout';
import styles from './index.module.css';

export default function Home() {
  const logo = useBaseUrl('/img/bfftools-mark.png');
  const browser = useBaseUrl('/img/bff-variant-detail-inspector.png');

  return (
    <Layout
      description="Convert metadata and genomic variants to Beacon Friendly Format (BFF) and validate the resulting collections against the Beacon v2 schemas.">
      <main className={styles.page}>
        <header className={styles.hero}>
          <div className={styles.heroInner}>
            <div>
              <h1>BFFtools</h1>
              <p className={styles.lede}>
                Convert metadata and genomic variants to Beacon Friendly Format (BFF).
              </p>
              <p className={styles.intro}>
                Build Beacon 2.3.0 collections from Excel workbooks, VCFs or SNP arrays.
                Validate the JSON on the command line and review variants in your browser.
              </p>
              <nav className={styles.actions} aria-label="Get started">
                <Link to="/docs/getting-started/installation">Install</Link>
                <Link to="/docs/getting-started/quick-start">Quick start</Link>
                <Link to="/docs/workflows/data-beaconization">Tutorial</Link>
                <Link to="/docs/reference/cli">CLI reference</Link>
              </nav>
              <div className={styles.links}>
                <Link to="/docs/reference/supported-data">Supported formats</Link>
                <Link to="/docs/about/citation">Publications</Link>
              </div>
            </div>
            <div className={styles.flow} aria-hidden="true">
              <div><strong>Input</strong><span>XLSX</span><span>VCF</span><span>TSV</span></div>
              <img src={logo} alt="" width="128" height="192" />
              <div><strong>BFF</strong><span>JSON</span><span>JSONL</span></div>
            </div>
          </div>
        </header>

        <section className={styles.section}>
          <div className={styles.heading}>
            <h2>Explore genomic variants</h2>
            <Link to="/docs/workflows/variant-browser">Variant browser guide</Link>
          </div>
          <p>
            Filter a cohort by gene, region or biosample. Open a variant to review
            its molecular effects, ClinVar annotations, sample calls and original BFF record.
          </p>
          <figure className={styles.preview}>
            <a href={browser}>
              <img src={browser} alt="BFFtools variant inspector open over the CINECA chromosome 22 results. Open the full-size image." />
            </a>
            <figcaption>
              A 25,000-variant subset of chromosome 22 from the synthetic CINECA cohort.
              The browser reads a local SQLite file without a server.
            </figcaption>
          </figure>
        </section>

        <section className={styles.section}>
          <div className={styles.heading}>
            <h2>Working with your data</h2>
            <Link to="/docs/overview">Workflow overview</Link>
          </div>
          <dl className={styles.guides}>
            <div>
              <dt><Link to="/docs/workflows/data-beaconization#1-prepare-metadata">Prepare metadata</Link></dt>
              <dd>Fill in the Excel template for individuals, biosamples, analyses, runs, cohorts and datasets.</dd>
            </div>
            <div>
              <dt><Link to="/docs/getting-started/annotation-data">Set up annotation</Link></dt>
              <dd>Install the reference files for raw VCF or SNP-array data.</dd>
            </div>
            <div>
              <dt><Link to="/docs/examples/hg38">Convert a VCF</Link></dt>
              <dd>Follow the GRCh38 example using a subset of chromosome 22 from the 1000 Genomes Project.</dd>
            </div>
            <div>
              <dt><Link to="/docs/reference/validation-and-reproducibility">Validate the output</Link></dt>
              <dd>Check the Beacon schemas, inspect known records and compare results across runs.</dd>
            </div>
          </dl>
        </section>
      </main>
    </Layout>
  );
}
