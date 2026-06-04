import type {SidebarsConfig} from '@docusaurus/plugin-content-docs';

const mainSidebar = [
  'intro',
  'roadmap',
  {
    type: 'category',
    label: 'Getting Started',
    collapsed: false,
    items: [
      'getting-started/installation',
      'getting-started/quick-start',
      'getting-started/project-structure',
      'getting-started/configuration',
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
          'core-concepts/pipelines/pipeline-parameters',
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

const sidebars: SidebarsConfig = {
  mainSidebar,
};

export default sidebars;
