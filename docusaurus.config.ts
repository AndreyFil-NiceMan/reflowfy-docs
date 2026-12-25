import {themes as prismThemes} from 'prism-react-renderer';
import type {Config} from '@docusaurus/types';
import type * as Preset from '@docusaurus/preset-classic';

const config: Config = {
  title: 'Reflowfy',
  tagline: 'A Python framework that moves records between systems as small, tracked jobs',
  favicon: 'img/favicon.svg',
  // The image build sets SITE_URL to the address the site is served at (the OpenShift Route).
  url: process.env.SITE_URL ?? 'https://reflowfy.dev',
  baseUrl: process.env.BASE_URL ?? '/',
  organizationName: 'AndreyFil-NiceMan',
  projectName: 'reflowfy-docs',
  trailingSlash: false,
  onBrokenLinks: 'throw',
  markdown: {
    mermaid: true,
    hooks: {
      onBrokenMarkdownLinks: 'warn',
    },
  },
  themes: [
    '@docusaurus/theme-mermaid',
    // Search in the reader's browser over an index made by the build: no hosted service, so it
    // also works on a network without internet access. The index does not exist in `start`.
    [
      '@easyops-cn/docusaurus-search-local',
      {
        docsRouteBasePath: '/',
        indexBlog: false,
        hashed: true,
        highlightSearchTermsOnTargetPage: true,
      },
    ],
  ],

  i18n: {
    defaultLocale: 'en',
    locales: ['en'],
    localeConfigs: {
      en: {label: 'English', direction: 'ltr'},
    },
  },

  presets: [
    [
      'classic',
      {
        docs: {
          sidebarPath: './sidebars.ts',
          editUrl: 'https://github.com/AndreyFil-NiceMan/reflowfy-docs/tree/main/',
          routeBasePath: '/',
          exclude: ['**/superpowers/**'],
        },
        blog: false,
        theme: {
          customCss: './src/css/custom.css',
        },
      } satisfies Preset.Options,
    ],
  ],

  themeConfig: {
    colorMode: {
      defaultMode: 'light',
      disableSwitch: false,
      respectPrefersColorScheme: true,
    },
    navbar: {
      title: 'Reflowfy',
      logo: {
        alt: '',
        src: 'img/logo.svg',
        srcDark: 'img/logo-dark.svg',
      },
      items: [
        {
          type: 'docSidebar',
          sidebarId: 'mainSidebar',
          position: 'left',
          label: 'Docs',
        },
        {to: '/recipes', label: 'Recipes', position: 'left'},
        {to: '/cli/init', label: 'CLI', position: 'left'},
        {to: '/roadmap', label: 'Roadmap', position: 'left'},
        {
          href: 'https://github.com/AndreyFil-NiceMan/reflowfy',
          label: 'GitHub',
          position: 'right',
        },
      ],
    },
    footer: {
      links: [
        {
          title: 'Start',
          items: [
            {label: 'Installation', to: '/getting-started/installation'},
            {label: 'Quick start', to: '/getting-started/quick-start'},
            {label: 'Configuration', to: '/getting-started/configuration'},
          ],
        },
        {
          title: 'Build',
          items: [
            {label: 'Pipeline basics', to: '/core-concepts/pipelines/pipeline-basics'},
            {label: 'Testing', to: '/testing/testing-pipelines'},
            {label: 'Recipes', to: '/recipes'},
          ],
        },
        {
          title: 'Operate',
          items: [
            {label: 'Executions', to: '/operations/executions'},
            {label: 'Observability', to: '/operations/observability'},
            {label: 'Kubernetes', to: '/deployment/kubernetes'},
          ],
        },
        {
          title: 'Project',
          items: [
            {label: 'Roadmap', to: '/roadmap'},
            {label: 'GitHub', href: 'https://github.com/AndreyFil-NiceMan/reflowfy'},
          ],
        },
      ],
      copyright: 'Reflowfy is open source under the MIT License.',
    },
    mermaid: {theme: {light: 'neutral', dark: 'dark'}},
    prism: {
      theme: prismThemes.github,
      darkTheme: {
        ...prismThemes.oneDark,
        // oneDark's own comment colour is too faint to read.
        styles: [...prismThemes.oneDark.styles, {types: ['comment'], style: {color: '#949dab'}}],
      },
      additionalLanguages: ['bash', 'yaml', 'python'],
    },
  } satisfies Preset.ThemeConfig,
};

export default config;
