import {themes as prismThemes} from 'prism-react-renderer';
import type {Config} from '@docusaurus/types';
import type * as Preset from '@docusaurus/preset-classic';

const config: Config = {
  title: 'Reflowfy',
  tagline: 'Horizontally scalable data movement and transformation framework',
  favicon: 'img/favicon.ico',
  url: 'https://reflowfy.dev',
  baseUrl: '/',
  organizationName: 'AndreyFil-NiceMan',
  projectName: 'reflowfy',
  onBrokenLinks: 'throw',
  markdown: {
    hooks: {
      onBrokenMarkdownLinks: 'warn',
    },
  },

  i18n: {
    defaultLocale: 'en',
    locales: ['en', 'he'],
    localeConfigs: {
      en: {label: 'English', direction: 'ltr'},
      he: {label: 'עברית', direction: 'rtl'},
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
        {
          type: 'localeDropdown',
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
            {label: 'Core Concepts', to: '/core-concepts/pipelines'},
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
