import {themes as prismThemes} from 'prism-react-renderer';
import type {Config} from '@docusaurus/types';
import type * as Preset from '@docusaurus/preset-classic';

// GitHub Pages serves project sites under the repository name.
const projectName = process.env.GITHUB_REPOSITORY?.split('/')[1] ?? 'bfftools';

const config: Config = {
  title: 'BFFtools Documentation',
  tagline: 'Convert and validate Beacon Friendly Format (BFF) data for Beacon v2',
  favicon: 'img/logo.png',
  url: 'https://cnag-biomedical-informatics.github.io',
  baseUrl: `/${projectName}/`,
  organizationName: 'CNAG-Biomedical-Informatics',
  projectName,
  onBrokenLinks: 'throw',
  i18n: {
    defaultLocale: 'en',
    locales: ['en'],
  },
  presets: [
    [
      'classic',
      {
        docs: {
          sidebarPath: './sidebars.ts',
        },
        blog: false,
        theme: {
          customCss: './src/css/custom.css',
        },
      } satisfies Preset.Options,
    ],
  ],
  themes: [
    [
      '@easyops-cn/docusaurus-search-local',
      {
        hashed: true,
        language: ['en'],
        indexDocs: true,
        indexBlog: false,
        docsRouteBasePath: '/docs',
      },
    ],
  ],
  themeConfig: {
    image: 'img/logo.png',
    colorMode: {
      respectPrefersColorScheme: true,
    },
    navbar: {
      title: 'BFFtools',
      logo: {
        alt: 'BFFtools',
        src: 'img/bfftools-mark.png',
      },
      items: [
        {
          type: 'docSidebar',
          sidebarId: 'docsSidebar',
          position: 'left',
          label: 'Docs',
        },
        {
          to: '/docs/getting-started/installation',
          label: 'Install',
          position: 'left',
        },
        {
          to: '/docs/getting-started/quick-start',
          label: 'Quick start',
          position: 'left',
        },
        {
          to: '/docs/workflows/data-beaconization',
          label: 'Tutorial',
          position: 'left',
        },
        {
          to: '/docs/reference/cli',
          label: 'CLI',
          position: 'left',
        },
        {
          to: '/docs/workflows/variant-browser',
          label: 'Browser',
          position: 'left',
        },
        {
          href: 'https://github.com/CNAG-Biomedical-Informatics/bfftools',
          label: 'GitHub',
          position: 'right',
        },
      ],
    },
    footer: {
      style: 'dark',
      links: [
        {
          title: 'Docs',
          items: [
            {
              label: 'Overview',
              to: '/docs/overview',
            },
            {
              label: 'Installation',
              to: '/docs/getting-started/installation',
            },
            {
              label: 'FAQ',
              to: '/docs/troubleshooting/faq',
            },
          ],
        },
        {
          title: 'Project',
          items: [
            {
              label: 'Repository',
              href: 'https://github.com/CNAG-Biomedical-Informatics/bfftools',
            },
            {
              label: 'Cite BFFtools',
              to: '/docs/about/citation',
            },
            {
              label: 'CNAG',
              href: 'https://www.cnag.eu',
            },
          ],
        },
      ],
      copyright: 'Copyright © 2023-2026 Manuel Rueda, CNAG.',
    },
    prism: {
      theme: prismThemes.github,
      darkTheme: prismThemes.dracula,
    },
  } satisfies Preset.ThemeConfig,
};

export default config;
