import type {SidebarsConfig} from '@docusaurus/plugin-content-docs';

const isHebrew = process.env.DOCUSAURUS_CURRENT_LOCALE === 'he';

const fullSidebar = [
  'intro',
  {
    type: 'category',
    label: 'Getting Started',
    collapsed: false,
    items: [
      'getting-started/installation',
      'getting-started/quick-start',
      'getting-started/project-structure',
    ],
  },
  {
    type: 'category',
    label: 'Core Concepts',
    items: [
      {
        type: 'category',
        label: 'Pipelines',
        items: [
          'core-concepts/pipelines/pipeline-basics',
          'core-concepts/pipelines/abstract-pipeline',
          'core-concepts/pipelines/id-based-pipeline',
        ],
      },
      'core-concepts/sources',
      'core-concepts/destinations',
      'core-concepts/transformations',
      'core-concepts/execution-modes',
    ],
  },
  {
    type: 'category',
    label: 'Sources Reference',
    items: [
      'sources/elasticsearch',
      'sources/sql',
      'sources/api',
      'sources/s3',
    ],
  },
  {
    type: 'category',
    label: 'Destinations Reference',
    items: [
      'destinations/kafka',
      'destinations/api',
      'destinations/console',
    ],
  },
  {
    type: 'category',
    label: 'CLI Reference',
    items: [
      'cli/init',
      'cli/new',
      'cli/run',
      'cli/build',
      'cli/deploy',
      'cli/check',
      'cli/test',
    ],
  },
  {
    type: 'category',
    label: 'Deployment',
    items: [
      'deployment/docker-compose',
      'deployment/kubernetes',
    ],
  },
];

const heSidebar = [
  {
    type: 'category',
    label: 'Getting Started',
    collapsed: false,
    items: [
      'getting-started/installation',
    ],
  },
];

const sidebars: SidebarsConfig = {
  mainSidebar: isHebrew ? heSidebar : fullSidebar,
};

export default sidebars;
