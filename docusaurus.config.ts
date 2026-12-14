import {themes as prismThemes} from 'prism-react-renderer';
import type {Config} from '@docusaurus/types';
import type * as Preset from '@docusaurus/preset-classic';

const config: Config = {
  title: 'Reflowfy',
  tagline: 'Horizontally scalable data movement and transformation framework',
  favicon: 'img/favicon.ico',
  // The deploy workflow sets these: a custom domain (repo variable PAGES_DOMAIN) is served
  // at its root, otherwise the site lives at <owner>.github.io/reflowfy-docs/.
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
  themes: ['@docusaurus/theme-mermaid'],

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
          editUrl: 'https://github.com/AndreyFil-NiceMan/reflowfy/tree/dev/',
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
      defaultMode: 'dark',
      disableSwitch: false,
      respectPrefersColorScheme: true,
    },
    navbar: {
      title: 'Reflowfy',
      logo: {
        alt: 'Reflowfy Logo',
        src: 'img/logo.png',
        style: {borderRadius: '6px'},
      },
      items: [
        {
          type: 'docSidebar',
          sidebarId: 'mainSidebar',
          position: 'left',
          label: 'Docs',
        },
        {
          href: 'https://github.com/AndreyFil-NiceMan/reflowfy',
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
            {label: 'Getting Started', to: '/getting-started/installation'},
            {label: 'Core Concepts', to: '/core-concepts/pipelines/pipeline-basics'},
            {label: 'CLI Reference', to: '/cli/init'},
          ],
        },
        {
          title: 'Community',
          items: [
            {
              label: 'GitHub',
              href: 'https://github.com/AndreyFil-NiceMan/reflowfy',
            },
          ],
        },
      ],
      copyright: `Copyright © ${new Date().getFullYear()} Reflowfy. MIT License.`,
    },
    prism: {
      theme: prismThemes.github,
      darkTheme: prismThemes.dracula,
      additionalLanguages: ['bash', 'yaml', 'python'],
    },
  } satisfies Preset.ThemeConfig,
};

export default config;
