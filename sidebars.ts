import type {SidebarsConfig} from '@docusaurus/plugin-content-docs';

const mainSidebar: SidebarsConfig[string] = [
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
          'core-concepts/pipelines/push-pipeline',
          'core-concepts/pipelines/pipeline-parameters',
          'core-concepts/pipelines/typed-records',
        ],
      },
      'core-concepts/sources',
      {
        type: 'category',
        label: 'Transformations',
        link: {type: 'doc', id: 'core-concepts/transformations'},
        items: [
          'core-concepts/per-record-and-async',
          'core-concepts/lookups',
          'core-concepts/skipping',
        ],
      },
      'core-concepts/destinations',
      'core-concepts/execution-modes',
      'core-concepts/secrets-and-auth',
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
      'sources/custom-sources',
    ],
  },
  {
    type: 'category',
    label: 'Destinations Reference',
    items: [
      'destinations/kafka',
      'destinations/rabbitmq',
      'destinations/ibm-mq',
      'destinations/api',
      'destinations/s3',
      'destinations/console',
      'destinations/per-record-destinations',
    ],
  },
  {
    type: 'category',
    label: 'Running Pipelines',
    items: [
      'operations/web-console',
      'operations/executions',
      'operations/retries',
      'operations/failed-records',
      'operations/deduplication',
      'operations/scheduling',
      'operations/chaining',
      'operations/observability',
      'operations/history',
      'operations/history-api',
    ],
  },
  {
    type: 'category',
    label: 'Testing',
    items: ['testing/testing-pipelines'],
  },
  'recipes',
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
      'cli/validate',
      'cli/skill',
      'cli/analytics',
      'cli/version',
    ],
  },
  {
    type: 'category',
    label: 'Deployment',
    items: [
      'deployment/docker-compose',
      'deployment/kubernetes',
      'deployment/upgrading',
    ],
  },
];

const sidebars: SidebarsConfig = {
  mainSidebar,
};

export default sidebars;
