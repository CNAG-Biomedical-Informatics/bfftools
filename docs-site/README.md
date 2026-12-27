# BFFtools Documentation

## Run locally

This site requires Node.js `20+`.

```bash
cd docs-site
npm ci
npm start
```

The local site uses `/bfftools/`. GitHub Actions builds use the repository name for the Pages path.

Create a production build:

```bash
npm run build
```

## External Markdown

The installation and example pages intentionally import Markdown from the repository-level `docker/`, `apptainer/`, `non-containerized/`, and `examples/` directories. Keep those files as the source of truth when updating installation instructions.
