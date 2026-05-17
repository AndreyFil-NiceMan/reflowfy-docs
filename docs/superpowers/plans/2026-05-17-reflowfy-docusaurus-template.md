# Reflowfy Docusaurus Docs Template Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a fully functional Docusaurus 3 documentation site for Reflowfy with real content sourced from the codebase at `/home/kofli/git-repos/reflowfy`.

**Architecture:** Docusaurus 3 with TypeScript config, structured sidebar by domain (Getting Started → Core Concepts → Sources → Destinations → IdBasedPipeline → CLI → Deployment). All code examples sourced from actual reflowfy tests and source files — no invented code.

**Tech Stack:** Docusaurus 3, TypeScript, React, MDX, Node.js/npm

---

## File Map

**Created:**
- `package.json`
- `docusaurus.config.ts`
- `sidebars.ts`
- `tsconfig.json`
- `src/pages/index.tsx`
- `src/css/custom.css`
- `docs/intro.md`
- `docs/getting-started/installation.md`
- `docs/getting-started/quick-start.md`
- `docs/getting-started/project-structure.md`
- `docs/core-concepts/pipelines.md`
- `docs/core-concepts/sources.md`
- `docs/core-concepts/destinations.md`
- `docs/core-concepts/transformations.md`
- `docs/core-concepts/execution-modes.md`
- `docs/sources/elasticsearch.md`
- `docs/sources/sql.md`
- `docs/sources/api.md`
- `docs/sources/s3.md`
- `docs/destinations/kafka.md`
- `docs/destinations/api.md`
- `docs/destinations/console.md`
- `docs/id-based-pipeline/overview.md`
- `docs/id-based-pipeline/examples.md`
- `docs/cli/init.md`
- `docs/cli/new.md`
- `docs/cli/run.md`
- `docs/cli/build.md`
- `docs/cli/deploy.md`
- `docs/cli/check.md`
- `docs/cli/test.md`
- `docs/deployment/docker-compose.md`
- `docs/deployment/kubernetes.md`

---

## Task 1: Scaffold Docusaurus 3 project

**Files:**
- Create: `package.json`
- Create: `docusaurus.config.ts`
- Create: `tsconfig.json`
- Create: `sidebars.ts`
- Create: `src/css/custom.css`

- [ ] **Step 1: Install Docusaurus in the existing repo**

```bash
cd /home/kofli/git-repos/reflowfy-docs
npx create-docusaurus@latest . classic --typescript --skip-install
```

When prompted about overwriting, answer yes. This scaffolds the base project.

- [ ] **Step 2: Install dependencies**

```bash
npm install
```

Expected: `node_modules/` created, no errors.

- [ ] **Step 3: Verify it boots**

```bash
npm run start -- --no-open &
sleep 8
kill %1
```

Expected: No fatal errors printed. A "Docusaurus website is running" message appears.

- [ ] **Step 4: Replace `docusaurus.config.ts` with reflowfy config**

Write `docusaurus.config.ts`:

```typescript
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
  onBrokenMarkdownLinks: 'warn',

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
        src: 'img/logo.svg',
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
```

- [ ] **Step 5: Write `sidebars.ts`**

```typescript
import type {SidebarsConfig} from '@docusaurus/plugin-content-docs';

const sidebars: SidebarsConfig = {
  mainSidebar: [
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
        'core-concepts/pipelines',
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
      label: 'IdBasedPipeline',
      items: [
        'id-based-pipeline/overview',
        'id-based-pipeline/examples',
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
  ],
};

export default sidebars;
```

- [ ] **Step 6: Write `src/css/custom.css`**

```css
:root {
  --ifm-color-primary: #4f46e5;
  --ifm-color-primary-dark: #4338ca;
  --ifm-color-primary-darker: #3730a3;
  --ifm-color-primary-darkest: #312e81;
  --ifm-color-primary-light: #6366f1;
  --ifm-color-primary-lighter: #818cf8;
  --ifm-color-primary-lightest: #a5b4fc;
  --ifm-code-font-size: 95%;
  --docusaurus-highlighted-code-line-bg: rgba(0, 0, 0, 0.1);
}

[data-theme='dark'] {
  --ifm-color-primary: #818cf8;
  --ifm-color-primary-dark: #6366f1;
  --ifm-color-primary-darker: #4f46e5;
  --ifm-color-primary-darkest: #4338ca;
  --ifm-color-primary-light: #a5b4fc;
  --ifm-color-primary-lighter: #c7d2fe;
  --ifm-color-primary-lightest: #e0e7ff;
  --docusaurus-highlighted-code-line-bg: rgba(0, 0, 0, 0.3);
}
```

- [ ] **Step 7: Verify build passes**

```bash
cd /home/kofli/git-repos/reflowfy-docs
npm run build 2>&1 | tail -20
```

Expected: `[SUCCESS] Generated static files` with no broken link errors.

- [ ] **Step 8: Commit**

```bash
cd /home/kofli/git-repos/reflowfy-docs
git add package.json package-lock.json docusaurus.config.ts sidebars.ts tsconfig.json src/css/custom.css
git commit -m "feat: scaffold Docusaurus 3 project with reflowfy config"
```

---

## Task 2: Landing page and intro

**Files:**
- Create: `src/pages/index.tsx`
- Create: `docs/intro.md`

- [ ] **Step 1: Write `src/pages/index.tsx`**

```tsx
import type {ReactNode} from 'react';
import Link from '@docusaurus/Link';
import useDocusaurusContext from '@docusaurus/useDocusaurusContext';
import Layout from '@theme/Layout';
import Heading from '@theme/Heading';
import styles from './index.module.css';

function HeroBanner() {
  return (
    <div className={styles.heroBanner}>
      <div className="container">
        <Heading as="h1" className={styles.heroTitle}>
          Reflowfy
        </Heading>
        <p className={styles.heroSubtitle}>
          Horizontally scalable data movement and transformation framework.
          Process millions of records with Kafka, KEDA autoscaling, and a modern decorator-driven API.
        </p>
        <div className={styles.buttons}>
          <Link className="button button--primary button--lg" to="/getting-started/installation">
            Get Started →
          </Link>
          <Link className="button button--secondary button--lg" to="/core-concepts/pipelines" style={{marginLeft: '1rem'}}>
            Core Concepts
          </Link>
        </div>
      </div>
    </div>
  );
}

type FeatureItem = {
  title: string;
  description: ReactNode;
};

const features: FeatureItem[] = [
  {
    title: 'Modern DX',
    description: (
      <>
        Define reusable sources, destinations, and transformations with <code>@source</code>,{' '}
        <code>@destination</code>, and <code>@transformation</code> decorators. Pipelines are
        auto-registered — no manual imports or registry calls.
      </>
    ),
  },
  {
    title: 'Horizontally Scalable',
    description: (
      <>
        Process millions of records in parallel via Apache Kafka. Workers scale from 0 to N
        automatically based on queue lag using KEDA — pay only for what you use.
      </>
    ),
  },
  {
    title: 'Kubernetes Native',
    description: (
      <>
        Deploy to OpenShift or Kubernetes with a single <code>reflowfy deploy</code> command.
        Built-in Helm charts, KEDA autoscaling, and PostgreSQL state management included.
      </>
    ),
  },
];

function Feature({title, description}: FeatureItem) {
  return (
    <div className={styles.feature}>
      <Heading as="h3">{title}</Heading>
      <p>{description}</p>
    </div>
  );
}

export default function Home(): ReactNode {
  const {siteConfig} = useDocusaurusContext();
  return (
    <Layout title={siteConfig.title} description={siteConfig.tagline}>
      <HeroBanner />
      <main>
        <section className={styles.features}>
          <div className="container">
            <div className={styles.featureGrid}>
              {features.map((props, idx) => (
                <Feature key={idx} {...props} />
              ))}
            </div>
          </div>
        </section>
      </main>
    </Layout>
  );
}
```

- [ ] **Step 2: Write `src/pages/index.module.css`**

```css
.heroBanner {
  padding: 4rem 0;
  text-align: center;
  background: linear-gradient(135deg, #1e1b4b 0%, #312e81 100%);
  overflow: hidden;
}

[data-theme='light'] .heroBanner {
  background: linear-gradient(135deg, #eef2ff 0%, #e0e7ff 100%);
}

.heroTitle {
  font-size: 3.5rem;
  color: #e0e7ff;
  margin-bottom: 0.5rem;
}

[data-theme='light'] .heroTitle {
  color: #312e81;
}

.heroSubtitle {
  font-size: 1.25rem;
  color: #c7d2fe;
  max-width: 640px;
  margin: 0 auto 2rem;
}

[data-theme='light'] .heroSubtitle {
  color: #4338ca;
}

.buttons {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-wrap: wrap;
  gap: 1rem;
}

.features {
  padding: 3rem 0;
}

.featureGrid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 2rem;
}

.feature {
  padding: 1.5rem;
  border: 1px solid var(--ifm-color-emphasis-200);
  border-radius: 8px;
}
```

- [ ] **Step 3: Write `docs/intro.md`**

```markdown
---
slug: /
sidebar_position: 1
---

# Introduction

**Reflowfy** is a horizontally scalable data movement and transformation framework.

It enables you to build pipelines that fetch data from sources (Elasticsearch, SQL, REST APIs, S3), apply custom transformations, and send results to destinations (Kafka, HTTP webhooks, console) — with millions+ record scalability powered by Apache Kafka and KEDA autoscaling.

## Why Reflowfy?

| Problem | Reflowfy Solution |
|---|---|
| Custom ETL scripts don't scale | Kafka-backed workers scale from 0 to N automatically |
| Boilerplate `__init__.py` registry management | Auto-registration via metaclass — define `name`, done |
| Hard to test pipelines locally | Local execution mode needs no Kafka or Kubernetes |
| K8s deployment is complex | `reflowfy deploy` handles the full stack |

## Key Concepts

- **Pipeline** — connects a source to transformations to a destination
- **Source** — where data comes from (Elasticsearch, SQL, API, S3)
- **Destination** — where data goes (Kafka, HTTP API, Console)
- **Transformation** — batch processing step applied between source and destination

## Quick Navigation

- **New to Reflowfy?** → [Installation](/getting-started/installation)
- **Want to understand how it works?** → [Core Concepts](/core-concepts/pipelines)
- **Looking for a specific connector?** → [Sources Reference](/sources/elasticsearch) or [Destinations Reference](/destinations/kafka)
- **Need the CLI?** → [CLI Reference](/cli/init)
```

- [ ] **Step 4: Verify build**

```bash
cd /home/kofli/git-repos/reflowfy-docs
npm run build 2>&1 | grep -E "error|Error|SUCCESS"
```

Expected: `[SUCCESS]` with no errors.

- [ ] **Step 5: Commit**

```bash
git add src/pages/index.tsx src/pages/index.module.css docs/intro.md
git commit -m "feat: add landing page and intro doc"
```

---

## Task 3: Getting Started section

**Files:**
- Create: `docs/getting-started/installation.md`
- Create: `docs/getting-started/quick-start.md`
- Create: `docs/getting-started/project-structure.md`

- [ ] **Step 1: Write `docs/getting-started/installation.md`**

```markdown
---
sidebar_position: 1
---

# Installation

## Requirements

- Python 3.10+
- pip or uv

## Install

```bash
pip install reflowfy
```

Or with uv:

```bash
uv add reflowfy
```

## Verify

```bash
reflowfy --help
```

Expected output:

```
Usage: reflowfy [OPTIONS] COMMAND [ARGS]...

  Reflowfy CLI Tool for easy deployment and management.

Options:
  --help  Show this message and exit.

Commands:
  build   Build Docker images for the project.
  check   Check if required services are running.
  deploy  Deploy the project to OpenShift/Kubernetes.
  init    Initialize a new Reflowfy project.
  new     Scaffold new Reflowfy components.
  run     Start the Reflowfy stack using Docker Compose.
  test    Run a pipeline locally for testing.
```

## Optional Dependencies

Install extras depending on your sources and destinations:

| Extra | When to use |
|---|---|
| `reflowfy[elasticsearch]` | Using `ElasticSource` |
| `reflowfy[sql]` | Using `SqlSource` |
| `reflowfy[s3]` | Using `S3Source` |
| `reflowfy[kafka]` | Using `KafkaDestination` |

```bash
pip install "reflowfy[elasticsearch,kafka]"
```
```

- [ ] **Step 2: Write `docs/getting-started/quick-start.md`**

```markdown
---
sidebar_position: 2
---

# Quick Start

Get a pipeline running in under 5 minutes.

## 1. Create a Project

```bash
reflowfy init my_project
cd my_project
```

This generates:

```
my_project/
├── pipelines/
│   └── my_pipeline.py
├── sources/
├── destinations/
├── transformations/
├── .env
└── docker-compose.yml
```

## 2. Look at the Sample Pipeline

`pipelines/my_pipeline.py` is pre-generated and ready to run:

```python
from reflowfy import AbstractPipeline, console_destination, mock_source

class MyPipeline(AbstractPipeline):
    name = "my_pipeline"

    def define_source(self, runtime_params):
        return mock_source(data=[
            {"id": 1, "name": "Alice"},
            {"id": 2, "name": "Bob"},
        ])

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return console_destination()
```

## 3. Test Locally (No Docker Required)

```bash
reflowfy test my_pipeline
```

Output:

```
================================================================================
📤 CONSOLE DESTINATION - Sending 2 records
================================================================================

Record 1:
{
  "id": 1,
  "name": "Alice"
}

Record 2:
{
  "id": 2,
  "name": "Bob"
}
```

## 4. Run the Full Stack

Start the full distributed stack (requires Docker):

```bash
reflowfy run --build
```

This starts: API, ReflowManager, Kafka, PostgreSQL, and Workers via Docker Compose.

## 5. Trigger a Pipeline via HTTP

```bash
curl -X POST http://localhost:8001/run \
  -H "Content-Type: application/json" \
  -d '{
    "pipeline_name": "my_pipeline",
    "runtime_params": {}
  }'
```

Response:

```json
{
  "execution_id": "abc123",
  "status": "dispatched"
}
```

## Next Steps

- [Project Structure](/getting-started/project-structure) — understand what each folder is for
- [Core Concepts: Pipelines](/core-concepts/pipelines) — learn the full pipeline API
- [Sources Reference](/sources/elasticsearch) — connect to real data
```

- [ ] **Step 3: Write `docs/getting-started/project-structure.md`**

```markdown
---
sidebar_position: 3
---

# Project Structure

After running `reflowfy init my_project`, you get:

```
my_project/
├── pipelines/          # Pipeline definitions (auto-registered)
├── sources/            # Reusable @source factory functions
├── destinations/       # Reusable @destination factory functions
├── transformations/    # Reusable @transformation factory functions
├── queries/            # Jinja2 query templates (e.g., Elasticsearch DSL)
├── .env                # Environment variables
└── docker-compose.yml  # Local dev stack
```

## pipelines/

Every Python file in this directory that defines a class with `name = "..."` is automatically discovered and registered. No `__init__.py` imports needed.

```python
# pipelines/user_sync.py
class UserSyncPipeline(AbstractPipeline):
    name = "user_sync"  # ← this triggers auto-registration
    ...
```

## sources/

Reusable pre-configured source factories decorated with `@source`. Import and call them inside `define_source()`.

```python
# sources/prod_elastic.py
from reflowfy import source, elastic_source

@source("prod_elastic")
def prod_elastic(**overrides):
    return elastic_source(url="http://es:9200", index="users", **overrides)
```

## destinations/

Same pattern as sources but using the `@destination` decorator.

```python
# destinations/prod_kafka.py
from reflowfy import destination, kafka_destination

@destination("prod_kafka")
def prod_kafka(**overrides):
    return kafka_destination(bootstrap_servers="kafka:9092", topic="output", **overrides)
```

## transformations/

Reusable transformation factories decorated with `@transformation`.

```python
# transformations/clean_names.py
from reflowfy import transformation

@transformation("clean_names")
def clean_names(**overrides):
    return CleanNamesTransformation(**overrides)
```

## queries/

Jinja2 template files (`.json` or `.j2`) for parameterized queries. Referenced in source configs as `query_file="queries/users.json"`.

## .env

All environment variables for the stack. Never commit secrets — use Docker secrets or a secrets manager in production.

```bash
# .env
ELASTIC_URL=http://localhost:9200
KAFKA_BOOTSTRAP_SERVERS=kafka:9092
POSTGRES_URL=postgresql://postgres:postgres@localhost:5432/reflowfy
```
```

- [ ] **Step 4: Verify build**

```bash
cd /home/kofli/git-repos/reflowfy-docs
npm run build 2>&1 | grep -E "error|Error|SUCCESS"
```

Expected: `[SUCCESS]`.

- [ ] **Step 5: Commit**

```bash
git add docs/getting-started/
git commit -m "feat: add Getting Started section (installation, quick-start, project-structure)"
```

---

## Task 4: Core Concepts section

**Files:**
- Create: `docs/core-concepts/pipelines.md`
- Create: `docs/core-concepts/sources.md`
- Create: `docs/core-concepts/destinations.md`
- Create: `docs/core-concepts/transformations.md`
- Create: `docs/core-concepts/execution-modes.md`

- [ ] **Step 1: Write `docs/core-concepts/pipelines.md`**

```markdown
---
sidebar_position: 1
---

# Pipelines

A pipeline connects a **source** to **transformations** to a **destination**. It is the top-level unit of work in Reflowfy.

## Defining a Pipeline

Subclass `AbstractPipeline` and implement the four required methods:

```python
from reflowfy import AbstractPipeline, PipelineParameter

class UserSyncPipeline(AbstractPipeline):
    name = "user_sync"           # unique identifier — triggers auto-registration
    rate_limit = 50              # max jobs per second (optional)

    def define_parameters(self):
        return [
            PipelineParameter(name="env", required=True, choices=["dev", "prod"]),
            PipelineParameter(name="uppercase", param_type=bool, default=False),
        ]

    def define_source(self, runtime_params):
        # Return a configured source based on params
        from sources.prod_elastic import prod_elastic
        return prod_elastic(base_query={"query": {"match": {"type": "user"}}})

    def define_transformations(self, records, runtime_params):
        from transformations.clean_names import clean_names
        transforms = [clean_names()]
        if runtime_params.get("uppercase"):
            from transformations.uppercase import uppercase
            transforms.append(uppercase())
        return transforms

    def define_destination(self, records, runtime_params):
        from destinations.prod_kafka import prod_kafka
        return prod_kafka()
```

## Auto-Registration

As soon as Python imports a file containing a class with `name = "..."`, the pipeline is registered. No manual registry calls needed.

```python
# This is enough — just importing the module registers it
from pipelines import user_sync  # ← triggers registration
```

The `reflowfy test` and `reflowfy run` commands auto-discover all files in your `pipelines/` directory.

## PipelineParameter

`PipelineParameter` describes what runtime values the pipeline accepts.

| Field | Type | Description |
|---|---|---|
| `name` | `str` | Parameter key used in API requests |
| `description` | `str` | Human-readable description |
| `required` | `bool` | Whether it must be provided (default: `False`) |
| `param_type` | `type` | Python type: `str`, `int`, `float`, `bool`, `list`, `dict` |
| `default` | `Any` | Default value if not provided |
| `choices` | `list` | Valid values (optional) |

## Rate Limiting

`rate_limit` controls how many jobs are dispatched per second to Kafka. Use it to protect downstream systems.

```python
class SlowPipeline(AbstractPipeline):
    name = "slow_pipeline"
    rate_limit = 5  # 5 jobs/second max
```

You can also make it dynamic:

```python
def define_rate_limit(self, runtime_params):
    return 5 if runtime_params.get("env") == "prod" else 100
```

## Cron Scheduling

Pipelines can be scheduled with a cron expression:

```python
class DailyReportPipeline(AbstractPipeline):
    name = "daily_report"
    schedule = "0 6 * * *"  # Every day at 6am UTC (5-field cron)
```

## Triggering via HTTP

```bash
curl -X POST http://localhost:8001/run \
  -H "Content-Type: application/json" \
  -d '{
    "pipeline_name": "user_sync",
    "runtime_params": {"env": "prod", "uppercase": true}
  }'
```

## Dry Run

Test without side effects — transformations run but the destination receives no data:

```bash
curl -X POST http://localhost:8001/run \
  -d '{"pipeline_name": "user_sync", "runtime_params": {}, "dry_run": true}'
```

## See Also

- [IdBasedPipeline](/id-based-pipeline/overview) — for per-ID fan-out patterns
- [Execution Modes](/core-concepts/execution-modes) — local vs distributed
```

- [ ] **Step 2: Write `docs/core-concepts/sources.md`**

```markdown
---
sidebar_position: 2
---

# Sources

A source defines **where data comes from**. It is responsible for fetching records and, in distributed mode, splitting work into jobs that Kafka workers consume in parallel.

## Built-in Sources

| Source | Class | Use Case |
|---|---|---|
| Elasticsearch | `ElasticSource` | Scroll-based pagination |
| SQL | `SqlSource` | ID-range or offset pagination |
| REST API (paginated) | `PaginatedAPISource` | Offset, page, cursor, or Link pagination |
| S3 | `S3Source` | Bucket object listing and content reading |

See [Sources Reference](/sources/elasticsearch) for full configuration of each.

## Reusable Sources with `@source`

Pre-configure a source once and reuse it across pipelines:

```python
# sources/prod_elastic.py
import os
from reflowfy import source, elastic_source

@source("prod_elastic")
def prod_elastic(**overrides):
    return elastic_source(
        url=os.getenv("ELASTIC_URL"),
        index="production-logs",
        **overrides
    )
```

Use it inside `define_source()`:

```python
def define_source(self, runtime_params):
    return prod_elastic(base_query={"query": {"match_all": {}}})
```

## Runtime Parameter Injection

Source configs support Jinja2 templates. Values are resolved from `runtime_params` at execution time:

```python
elastic_source(
    url="http://es:9200",
    index="users",
    base_query={
        "query": {
            "term": {"env": "{{ env }}"}  # resolved from runtime_params["env"]
        }
    }
)
```

## Health Checks

Most sources support an optional health check that verifies connectivity before a pipeline runs:

```python
elastic_source(
    url=os.getenv("ELASTIC_URL"),
    index="users",
    health_check_enabled=True,  # default: True
)
```

## Custom Sources

Subclass `BaseSource` and implement three methods:

```python
from reflowfy.sources.base import BaseSource, SourceJob

class MySource(BaseSource):
    def fetch(self, runtime_params, limit=None):
        # Local mode: return a list of records
        return [{"id": 1}, {"id": 2}]

    def split_jobs(self, runtime_params, batch_size=1000):
        # Distributed mode: yield SourceJob instances
        for chunk in self._get_chunks():
            yield SourceJob(data=chunk, metadata={})

    def fetch_jobs(self, runtime_params):
        # Called by workers to fetch data for a specific job
        return self.fetch(runtime_params)
```
```

- [ ] **Step 3: Write `docs/core-concepts/destinations.md`**

```markdown
---
sidebar_position: 3
---

# Destinations

A destination defines **where processed data goes**. Destinations receive the final batch of records after all transformations have been applied.

## Built-in Destinations

| Destination | Class | Use Case |
|---|---|---|
| Kafka | `KafkaDestination` | High-throughput event streaming |
| HTTP API | `ApiDestination` | Webhooks and REST endpoints |
| Console | `ConsoleDestination` | Local testing and debugging |

See [Destinations Reference](/destinations/kafka) for full configuration of each.

## Reusable Destinations with `@destination`

Pre-configure a destination once and reuse it across pipelines:

```python
# destinations/prod_kafka.py
from reflowfy import destination, kafka_destination

@destination("prod_kafka")
def prod_kafka(**overrides):
    return kafka_destination(
        bootstrap_servers="kafka:9092",
        topic="processed-events",
        **overrides
    )
```

Use it inside `define_destination()`:

```python
def define_destination(self, records, runtime_params):
    return prod_kafka()
```

## Retry Configuration

All destinations support configurable retry behavior:

```python
from reflowfy.destinations.base import RetryConfig
from reflowfy import kafka_destination

kafka_destination(
    bootstrap_servers="kafka:9092",
    topic="output",
    retry_config=RetryConfig(
        max_attempts=3,
        wait_seconds=2.0,
    )
)
```

## Health Checks

API and Kafka destinations support health checks to verify connectivity before a pipeline runs:

```python
from reflowfy import api_destination

api_destination(
    url="https://api.example.com/webhook",
    health_check_enabled=True,  # default: True
)
```

## Custom Destinations

Subclass `BaseDestination` and implement `send()`:

```python
from reflowfy.destinations.base import BaseDestination

class MyDestination(BaseDestination):
    async def send(self, records, metadata=None):
        for record in records:
            # write to your system
            await my_client.write(record)
```
```

- [ ] **Step 4: Write `docs/core-concepts/transformations.md`**

```markdown
---
sidebar_position: 4
---

# Transformations

A transformation is a **batch processing step** applied to records between source and destination. Transformations run in order — each receives the output of the previous one.

## Defining a Transformation

Subclass `BaseTransformation` and implement `apply()`:

```python
from reflowfy.transformations.base import BaseTransformation

class UppercaseNames(BaseTransformation):
    name = "uppercase_names"

    def apply(self, records, runtime_params):
        for record in records:
            if "name" in record:
                record["name"] = record["name"].upper()
        return records
```

## Reusable Transformations with `@transformation`

Use the decorator for factory functions:

```python
# transformations/clean_names.py
from reflowfy import transformation
from reflowfy.transformations.base import BaseTransformation

class CleanNamesTransformation(BaseTransformation):
    name = "clean_names"

    def apply(self, records, runtime_params):
        for r in records:
            if "name" in r:
                r["name"] = r["name"].strip().title()
        return records

@transformation("clean_names")
def clean_names(**overrides):
    return CleanNamesTransformation(**overrides)
```

Use inside `define_transformations()`:

```python
def define_transformations(self, records, runtime_params):
    return [clean_names()]
```

## Conditional Transformations

Apply transformations based on runtime params or record content:

```python
def define_transformations(self, records, runtime_params):
    transforms = [clean_names()]
    if runtime_params.get("uppercase"):
        transforms.append(uppercase_names())
    if len(records) > 5000:
        transforms.append(chunk_large_payloads())
    return transforms
```

## Runtime Context in `apply()`

The `runtime_params` dict passed to `apply()` contains both user-supplied params and execution metadata:

| Key | Description |
|---|---|
| `execution_id` | Unique ID for this pipeline run |
| `batch_id` | ID of the current job/batch |
| `pipeline_name` | Name of the running pipeline |
| `dry_run` | `True` if this is a dry run |

## Transformation Order

Transformations run in the order returned by `define_transformations()`. Each transformation's output is the next one's input. If a transformation returns an empty list, subsequent transformations receive an empty list.
```

- [ ] **Step 5: Write `docs/core-concepts/execution-modes.md`**

```markdown
---
sidebar_position: 5
---

# Execution Modes

Reflowfy has two execution modes: **local** for development and **distributed** for production.

## Local Mode

In local mode, the pipeline runs in a single Python process with no Kafka or Kubernetes.

Use `reflowfy test` to run locally:

```bash
reflowfy test my_pipeline --params '{"env": "dev"}'
```

**What happens:**
1. Source `fetch()` is called directly — returns records as a list
2. Transformations apply in order
3. Destination `send()` is called with the final records
4. Results print to console (if using `ConsoleDestination`)

Best for: development, CI, unit testing, dry runs.

## Distributed Mode

In distributed mode, the full Kafka-backed stack processes millions of records in parallel.

```
POST /run
  ↓
ReflowManager (port 8001)
  ↓ rate-limited dispatch
Kafka Topic (reflow.jobs)
  ↓
Worker Pool (KEDA-autoscaled)
  ↓ results written to PostgreSQL
```

**What happens:**
1. Source `split_jobs()` is called — yields `SourceJob` objects
2. Each job is rate-limited and dispatched to the `reflow.jobs` Kafka topic
3. Workers consume jobs, apply transformations, send to destination
4. Execution state is tracked in PostgreSQL
5. KEDA scales workers from 0 to N based on Kafka lag

Start the full stack:

```bash
reflowfy run --build   # first time (builds images)
reflowfy run -d        # subsequent starts (background)
```

Trigger a pipeline:

```bash
curl -X POST http://localhost:8001/run \
  -H "Content-Type: application/json" \
  -d '{"pipeline_name": "my_pipeline", "runtime_params": {}}'
```

## Choosing a Mode

| | Local | Distributed |
|---|---|---|
| Kafka required | No | Yes |
| Docker required | No | Yes |
| Scale | Single process | Unlimited workers |
| Use for | Dev, testing, CI | Production, large datasets |
| Command | `reflowfy test` | `reflowfy run` + HTTP |
```

- [ ] **Step 6: Verify build**

```bash
cd /home/kofli/git-repos/reflowfy-docs
npm run build 2>&1 | grep -E "error|Error|SUCCESS"
```

Expected: `[SUCCESS]`.

- [ ] **Step 7: Commit**

```bash
git add docs/core-concepts/
git commit -m "feat: add Core Concepts section (pipelines, sources, destinations, transformations, execution modes)"
```

---

## Task 5: Sources Reference section

**Files:**
- Create: `docs/sources/elasticsearch.md`
- Create: `docs/sources/sql.md`
- Create: `docs/sources/api.md`
- Create: `docs/sources/s3.md`

- [ ] **Step 1: Write `docs/sources/elasticsearch.md`**

```markdown
---
sidebar_position: 1
---

# Elasticsearch Source

The `ElasticSource` fetches data from Elasticsearch using the **Scroll API** for reliable pagination over large datasets.

## Import

```python
from reflowfy import elastic_source
# or
from reflowfy.sources.elastic import ElasticSource
```

## Configuration

| Parameter | Type | Default | Description |
|---|---|---|---|
| `url` | `str` | required | Elasticsearch URL |
| `index` | `str` | required | Index pattern to query |
| `base_query` | `dict` | required | Query DSL (supports Jinja2) |
| `scroll` | `str` | `"2m"` | Scroll window duration |
| `size` | `int` | `1000` | Documents per scroll page (= job size) |
| `auth` | `tuple` | `None` | `(username, password)` for basic auth |
| `verify_certs` | `bool` | `True` | Verify SSL certificates |
| `health_check_enabled` | `bool` | `True` | Check connectivity before running |

## Example

```python
from reflowfy import AbstractPipeline, elastic_source, console_destination

class LogsPipeline(AbstractPipeline):
    name = "logs_pipeline"

    def define_source(self, runtime_params):
        return elastic_source(
            url="http://elasticsearch:9200",
            index="app-logs-*",
            base_query={
                "query": {
                    "range": {
                        "timestamp": {
                            "gte": "now-1d/d",
                            "lt": "now/d"
                        }
                    }
                },
                "sort": [{"timestamp": {"order": "asc"}}]
            },
            size=500,
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return console_destination()
```

## With Authentication

```python
elastic_source(
    url="https://my-cluster.elastic.cloud",
    index="users",
    base_query={"query": {"match_all": {}}},
    auth=("elastic", "my-password"),
    verify_certs=True,
)
```

## Runtime Parameter Injection (Jinja2)

Use `{{ param_name }}` in any string value inside `base_query`. Values are resolved from `runtime_params` at execution time:

```python
from reflowfy import AbstractPipeline, elastic_source, PipelineParameter

class FilteredLogsPipeline(AbstractPipeline):
    name = "filtered_logs"

    def define_parameters(self):
        return [
            PipelineParameter(name="env", required=True, choices=["dev", "prod"]),
            PipelineParameter(name="level", default="ERROR"),
        ]

    def define_source(self, runtime_params):
        return elastic_source(
            url="http://elasticsearch:9200",
            index="logs-{{ env }}",
            base_query={
                "query": {
                    "bool": {
                        "must": [
                            {"term": {"level": "{{ level }}"}},
                            {"term": {"env": "{{ env }}"}}
                        ]
                    }
                }
            },
        )
```

Trigger with:

```bash
curl -X POST http://localhost:8001/run \
  -d '{"pipeline_name": "filtered_logs", "runtime_params": {"env": "prod", "level": "WARN"}}'
```

## Reusable Source

```python
# sources/prod_elastic.py
import os
from reflowfy import source, elastic_source

@source("prod_elastic")
def prod_elastic(**overrides):
    return elastic_source(
        url=os.getenv("ELASTIC_URL", "http://elasticsearch:9200"),
        index="production-*",
        **overrides,
    )
```
```

- [ ] **Step 2: Write `docs/sources/sql.md`**

```markdown
---
sidebar_position: 2
---

# SQL Source

The `SqlSource` fetches data from SQL databases using **ID-range or offset pagination**. Supports any database supported by SQLAlchemy (PostgreSQL, MySQL, SQLite, etc.).

## Import

```python
from reflowfy import sql_source
# or
from reflowfy.sources.sql import SqlSource
```

## Configuration

| Parameter | Type | Default | Description |
|---|---|---|---|
| `connection_url` | `str` | required | SQLAlchemy connection URL |
| `query` | `str` | required | SQL query (supports Jinja2) |
| `id_column` | `str` | `None` | Column for ID-range splitting |
| `time_column` | `str` | `None` | Column for time-window splitting |
| `batch_size` | `int` | `1000` | Records per job |

## Example

```python
from reflowfy import AbstractPipeline, sql_source, console_destination

class UsersPipeline(AbstractPipeline):
    name = "users_pipeline"

    def define_source(self, runtime_params):
        return sql_source(
            connection_url="postgresql://user:pass@localhost:5432/mydb",
            query="SELECT id, name, email FROM users WHERE active = true",
            id_column="id",
            batch_size=500,
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return console_destination()
```

## With Jinja2 Parameters

```python
from reflowfy import AbstractPipeline, sql_source, PipelineParameter

class FilteredUsersPipeline(AbstractPipeline):
    name = "filtered_users"

    def define_parameters(self):
        return [
            PipelineParameter(name="status", default="active"),
        ]

    def define_source(self, runtime_params):
        return sql_source(
            connection_url="postgresql://user:pass@localhost:5432/mydb",
            query="SELECT * FROM users WHERE status = '{{ status }}'",
            batch_size=1000,
        )
```

## Connection URL Formats

```
# PostgreSQL
postgresql://user:password@host:5432/database

# MySQL
mysql+pymysql://user:password@host:3306/database

# SQLite (local testing)
sqlite:///path/to/db.sqlite3
```
```

- [ ] **Step 3: Write `docs/sources/api.md`**

```markdown
---
sidebar_position: 3
---

# HTTP API Source (Paginated)

The `PaginatedAPISource` fetches data from REST APIs with built-in support for multiple pagination styles: **offset**, **page**, **cursor**, and **Link header**.

## Import

```python
from reflowfy import paginated_api_source
# or
from reflowfy.sources.api import PaginatedAPISource
```

## Configuration

| Parameter | Type | Default | Description |
|---|---|---|---|
| `base_url` | `str` | required | Base API URL |
| `endpoint` | `str` | required | API endpoint path |
| `method` | `str` | `"GET"` | HTTP method |
| `pagination_type` | `str` | `"offset"` | `offset`, `page`, `cursor`, or `link` |
| `page_size` | `int` | `100` | Records per page |
| `auth_type` | `str` | `None` | `bearer`, `apikey`, or `basic` |
| `auth_token` | `str` | `None` | Token or credentials |
| `headers` | `dict` | `{}` | Custom HTTP headers |
| `data_key` | `str` | `"data"` | Response key containing records |
| `total_key` | `str` | `"total"` | Response key containing total count |
| `timeout` | `float` | `30.0` | Request timeout in seconds |
| `health_check_enabled` | `bool` | `True` | Check connectivity before running |

## Offset Pagination Example

```python
from reflowfy import AbstractPipeline, paginated_api_source, console_destination

class UsersPipeline(AbstractPipeline):
    name = "api_users"

    def define_source(self, runtime_params):
        return paginated_api_source(
            base_url="https://api.example.com",
            endpoint="/users",
            pagination_type="offset",
            page_size=100,
            auth_type="bearer",
            auth_token="my-api-token",
            data_key="users",
            total_key="total_count",
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return console_destination()
```

## Cursor Pagination Example

```python
paginated_api_source(
    base_url="https://api.example.com",
    endpoint="/events",
    pagination_type="cursor",
    cursor_param="after",
    cursor_response_key="next_cursor",
    page_size=200,
)
```

## Authentication Types

```python
# Bearer token
paginated_api_source(..., auth_type="bearer", auth_token="my-token")

# API key header
paginated_api_source(..., auth_type="apikey", auth_token="my-key")

# Basic auth (user:password)
paginated_api_source(..., auth_type="basic", auth_token="user:password")
```
```

- [ ] **Step 4: Write `docs/sources/s3.md`**

```markdown
---
sidebar_position: 4
---

# S3 Source

The `S3Source` lists and reads objects from AWS S3 (or any S3-compatible service). Supports prefix filtering, content parsing, and prefix-based job splitting for parallel processing.

## Import

```python
from reflowfy import s3_source
# or
from reflowfy.sources.s3 import S3Source
```

## Configuration

| Parameter | Type | Default | Description |
|---|---|---|---|
| `bucket` | `str` | required | S3 bucket name |
| `prefix` | `str` | `""` | Object key prefix filter |
| `file_pattern` | `str` | `None` | Glob pattern (e.g., `"*.json"`) |
| `page_size` | `int` | `1000` | Objects per page |
| `read_content` | `bool` | `True` | Read object content (vs. metadata only) |
| `content_type` | `str` | `"json"` | `json`, `csv`, `text`, or `binary` |
| `aws_access_key_id` | `str` | env | AWS access key |
| `aws_secret_access_key` | `str` | env | AWS secret key |
| `region_name` | `str` | `"us-east-1"` | AWS region |
| `endpoint_url` | `str` | `None` | Custom endpoint (for MinIO, LocalStack, etc.) |

## Example

```python
from reflowfy import AbstractPipeline, s3_source, console_destination

class S3LogsPipeline(AbstractPipeline):
    name = "s3_logs"

    def define_source(self, runtime_params):
        return s3_source(
            bucket="my-data-bucket",
            prefix="logs/2024/",
            file_pattern="*.json",
            content_type="json",
            page_size=500,
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return console_destination()
```

## With Custom Credentials

```python
s3_source(
    bucket="my-bucket",
    prefix="data/",
    aws_access_key_id="AKIA...",
    aws_secret_access_key="secret",
    region_name="eu-west-1",
)
```

## MinIO / LocalStack

```python
s3_source(
    bucket="local-bucket",
    endpoint_url="http://localhost:9000",  # MinIO
    aws_access_key_id="minioadmin",
    aws_secret_access_key="minioadmin",
    region_name="us-east-1",
)
```

## Metadata-Only Mode

Read only key, size, and last-modified without downloading file content:

```python
s3_source(
    bucket="my-bucket",
    prefix="uploads/",
    read_content=False,  # just metadata
)
```
```

- [ ] **Step 5: Verify build**

```bash
cd /home/kofli/git-repos/reflowfy-docs
npm run build 2>&1 | grep -E "error|Error|SUCCESS"
```

Expected: `[SUCCESS]`.

- [ ] **Step 6: Commit**

```bash
git add docs/sources/
git commit -m "feat: add Sources Reference section (Elasticsearch, SQL, API, S3)"
```

---

## Task 6: Destinations Reference section

**Files:**
- Create: `docs/destinations/kafka.md`
- Create: `docs/destinations/api.md`
- Create: `docs/destinations/console.md`

- [ ] **Step 1: Write `docs/destinations/kafka.md`**

```markdown
---
sidebar_position: 1
---

# Kafka Destination

The `KafkaDestination` sends records to Apache Kafka using an async `aiokafka` producer. Supports SASL authentication, compression, and configurable retry.

## Import

```python
from reflowfy import kafka_destination
# or
from reflowfy.destinations.kafka import KafkaDestination
```

## Configuration

| Parameter | Type | Default | Description |
|---|---|---|---|
| `bootstrap_servers` | `str \| list` | required | Kafka broker addresses |
| `topic` | `str` | required | Target topic name |
| `compression_type` | `str` | `"gzip"` | `gzip`, `snappy`, or `lz4` |
| `security_protocol` | `str` | `None` | e.g. `"SASL_PLAINTEXT"` |
| `sasl_mechanism` | `str` | `None` | e.g. `"SCRAM-SHA-256"` |
| `sasl_username` | `str` | `None` | SASL username |
| `sasl_password` | `str` | `None` | SASL password |
| `retry_config` | `RetryConfig` | `None` | Retry policy |

## Example

```python
from reflowfy import AbstractPipeline, elastic_source, kafka_destination

class SyncPipeline(AbstractPipeline):
    name = "sync_to_kafka"

    def define_source(self, runtime_params):
        return elastic_source(
            url="http://elasticsearch:9200",
            index="users",
            base_query={"query": {"match_all": {}}},
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return kafka_destination(
            bootstrap_servers="kafka:9092",
            topic="processed-users",
            compression_type="gzip",
        )
```

## With SASL Authentication

```python
kafka_destination(
    bootstrap_servers="kafka.prod.example.com:9093",
    topic="output-events",
    security_protocol="SASL_PLAINTEXT",
    sasl_mechanism="SCRAM-SHA-256",
    sasl_username="kafka-user",
    sasl_password="kafka-password",
)
```

## With Retry Policy

```python
from reflowfy.destinations.base import RetryConfig

kafka_destination(
    bootstrap_servers="kafka:9092",
    topic="output",
    retry_config=RetryConfig(max_attempts=5, wait_seconds=3.0),
)
```

## Reusable Destination

```python
# destinations/prod_kafka.py
import os
from reflowfy import destination, kafka_destination

@destination("prod_kafka")
def prod_kafka(**overrides):
    return kafka_destination(
        bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092"),
        topic=os.getenv("KAFKA_OUTPUT_TOPIC", "output"),
        **overrides,
    )
```
```

- [ ] **Step 2: Write `docs/destinations/api.md`**

```markdown
---
sidebar_position: 2
---

# HTTP API Destination (Webhooks)

The `ApiDestination` sends records to HTTP endpoints. Supports individual or batched requests, authentication, custom headers, retry, and optional health checks.

## Import

```python
from reflowfy import api_destination
# or
from reflowfy.destinations.api import ApiDestination
```

## Configuration

| Parameter | Type | Default | Description |
|---|---|---|---|
| `url` | `str` | required | Target URL |
| `method` | `str` | `"POST"` | HTTP method (`POST`, `PUT`, `PATCH`) |
| `headers` | `dict` | `{}` | Custom HTTP headers |
| `auth_type` | `str` | `None` | `bearer`, `apikey`, or `basic` |
| `auth_token` | `str` | `None` | Token or credentials |
| `timeout` | `float` | `30.0` | Request timeout in seconds |
| `batch_requests` | `bool` | `False` | Send all records in a single request |
| `params` | `dict` | `None` | URL query parameters |
| `body` | `dict` | `None` | Static fields merged into every request body |
| `retry_config` | `RetryConfig` | `None` | Retry policy |
| `health_check_enabled` | `bool` | `True` | Check endpoint before running |

## Per-Record Requests (Default)

Each record is sent as a separate POST request:

```python
from reflowfy import AbstractPipeline, paginated_api_source, api_destination

class WebhookPipeline(AbstractPipeline):
    name = "webhook_sync"

    def define_source(self, runtime_params):
        return paginated_api_source(
            base_url="https://source-api.example.com",
            endpoint="/records",
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return api_destination(
            url="https://webhook.example.com/ingest",
            method="POST",
            auth_type="bearer",
            auth_token="my-token",
            timeout=10.0,
        )
```

## Batched Requests

Send all records in a single request body:

```python
api_destination(
    url="https://api.example.com/bulk",
    batch_requests=True,
    headers={"X-Source": "reflowfy"},
)
```

## Static Body Fields

Merge extra fields into every request body alongside the record:

```python
api_destination(
    url="https://api.example.com/events",
    body={"source": "reflowfy", "version": "1"},
)
```

## With Retry Policy

```python
from reflowfy.destinations.base import RetryConfig

api_destination(
    url="https://api.example.com/webhook",
    retry_config=RetryConfig(max_attempts=3, wait_seconds=1.5),
)
```
```

- [ ] **Step 3: Write `docs/destinations/console.md`**

```markdown
---
sidebar_position: 3
---

# Console Destination

The `ConsoleDestination` prints records to stdout. It is designed for **local testing and debugging** — no external systems required.

## Import

```python
from reflowfy import console_destination
# or
from reflowfy.destinations.console import ConsoleDestination
```

## Configuration

| Parameter | Type | Default | Description |
|---|---|---|---|
| `pretty_print` | `bool` | `True` | Pretty-print JSON output |
| `max_records_display` | `int` | `10` | Max records to display (rest summarized) |

## Example

```python
from reflowfy import AbstractPipeline, mock_source, console_destination

class TestPipeline(AbstractPipeline):
    name = "test_pipeline"

    def define_source(self, runtime_params):
        return mock_source(data=[
            {"id": 1, "name": "Alice", "active": True},
            {"id": 2, "name": "Bob", "active": False},
        ])

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return console_destination(pretty_print=True)
```

Output:

```
================================================================================
📤 CONSOLE DESTINATION - Sending 2 records
================================================================================

Record 1:
{
  "id": 1,
  "name": "Alice",
  "active": true
}

Record 2:
{
  "id": 2,
  "name": "Bob",
  "active": false
}
```

## Compact Output

```python
console_destination(pretty_print=False, max_records_display=5)
```

## Reusable Destination

```python
# destinations/dev_console.py
from reflowfy import destination, console_destination

@destination("dev_console")
def dev_console(**overrides):
    return console_destination(pretty_print=True, **overrides)
```
```

- [ ] **Step 4: Verify build**

```bash
cd /home/kofli/git-repos/reflowfy-docs
npm run build 2>&1 | grep -E "error|Error|SUCCESS"
```

Expected: `[SUCCESS]`.

- [ ] **Step 5: Commit**

```bash
git add docs/destinations/
git commit -m "feat: add Destinations Reference section (Kafka, API, Console)"
```

---

## Task 7: IdBasedPipeline section

**Files:**
- Create: `docs/id-based-pipeline/overview.md`
- Create: `docs/id-based-pipeline/examples.md`

- [ ] **Step 1: Write `docs/id-based-pipeline/overview.md`**

```markdown
---
sidebar_position: 1
---

# IdBasedPipeline

`IdBasedPipeline` is a specialized pipeline for **per-ID fan-out patterns** — when you need to fetch and process data for a list of individual IDs.

## When to Use

Use `IdBasedPipeline` when:
- You have a list of IDs (user IDs, order IDs, entity keys)
- Each ID requires a separate source query (e.g., `/users/{id}/records`)
- You want Kafka to parallelize processing across thousands of IDs

Use `AbstractPipeline` when you're paginating a single large dataset without per-ID logic.

## How It Works

1. You provide `ids` in `runtime_params`
2. Reflowfy creates one job per ID (or per batch of IDs if `ids_batch_size > 1`)
3. Each job calls `define_source()` with `current_ids` injected into `runtime_params`
4. Workers process each job independently and in parallel

## Defining an IdBasedPipeline

```python
from reflowfy.core.id_based_pipeline import IdBasedPipeline

class UserRecordsPipeline(IdBasedPipeline):
    name = "user_records"
    rate_limit = 20

    def define_source(self, runtime_params):
        # current_ids is always a list — even in single-ID mode it's [id]
        user_id = runtime_params["current_ids"][0]
        return paginated_api_source(
            base_url="https://api.example.com",
            endpoint=f"/users/{user_id}/records",
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return kafka_destination(
            bootstrap_servers="kafka:9092",
            topic="user-records",
        )
```

## Triggering

Provide `ids` in `runtime_params`:

```bash
curl -X POST http://localhost:8001/run \
  -H "Content-Type: application/json" \
  -d '{
    "pipeline_name": "user_records",
    "runtime_params": {
      "ids": [1001, 1002, 1003, 1004, 1005]
    }
  }'
```

Reflowfy creates 5 jobs — one per ID — dispatched to Kafka in parallel.

## Batch Mode (`ids_batch_size`)

Process multiple IDs per source resolution (useful when your API accepts bulk ID queries):

```python
class BulkSyncPipeline(IdBasedPipeline):
    name = "bulk_sync"
    ids_batch_size = 10  # 10 IDs per source call

    def define_source(self, runtime_params):
        ids = runtime_params["current_ids"]  # list of up to 10
        return paginated_api_source(
            base_url="https://api.example.com",
            endpoint="/users/bulk",
            method="POST",
            # pass ids in the request body via a transformation or source config
        )
```

## Built-in `ids` Parameter

`IdBasedPipeline` automatically includes a required `ids` parameter. You do not need to declare it in `define_parameters()`. It is injected as `current_ids` into every source call.
```

- [ ] **Step 2: Write `docs/id-based-pipeline/examples.md`**

```markdown
---
sidebar_position: 2
---

# IdBasedPipeline Examples

## Example 1: Sync Per-User API Data to Kafka

Fetch records for each user ID from a paginated API and send to Kafka.

```python
import os
from reflowfy.core.id_based_pipeline import IdBasedPipeline
from reflowfy import paginated_api_source, kafka_destination

class UserActivityPipeline(IdBasedPipeline):
    name = "user_activity_sync"
    rate_limit = 10

    def define_source(self, runtime_params):
        user_id = runtime_params["current_ids"][0]
        return paginated_api_source(
            base_url=os.getenv("API_BASE_URL"),
            endpoint=f"/users/{user_id}/activity",
            auth_type="bearer",
            auth_token=os.getenv("API_TOKEN"),
            pagination_type="cursor",
            cursor_param="after",
            cursor_response_key="next_cursor",
            data_key="events",
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return kafka_destination(
            bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS"),
            topic="user-activity",
        )
```

Trigger with 1000 user IDs:

```bash
curl -X POST http://localhost:8001/run \
  -d '{
    "pipeline_name": "user_activity_sync",
    "runtime_params": {"ids": [1, 2, 3, ..., 1000]}
  }'
```

Reflowfy creates 1000 parallel jobs automatically.

## Example 2: Batch Mode — 10 IDs Per Query

```python
from reflowfy.core.id_based_pipeline import IdBasedPipeline
from reflowfy import paginated_api_source, console_destination

class BulkOrderSyncPipeline(IdBasedPipeline):
    name = "bulk_order_sync"
    ids_batch_size = 10  # process 10 order IDs per job

    def define_source(self, runtime_params):
        order_ids = runtime_params["current_ids"]  # list of up to 10
        ids_param = ",".join(str(i) for i in order_ids)
        return paginated_api_source(
            base_url="https://orders-api.example.com",
            endpoint=f"/orders?ids={ids_param}",
            data_key="orders",
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return console_destination()
```

With 100 IDs and `ids_batch_size=10`, Reflowfy creates 10 jobs (10 IDs each).

## Example 3: Local Testing with `reflowfy test`

Test an IdBasedPipeline locally without Kafka:

```bash
reflowfy test user_activity_sync --params '{"ids": [42, 43]}'
```

Output prints to console for each ID.
```

- [ ] **Step 3: Verify build**

```bash
cd /home/kofli/git-repos/reflowfy-docs
npm run build 2>&1 | grep -E "error|Error|SUCCESS"
```

Expected: `[SUCCESS]`.

- [ ] **Step 4: Commit**

```bash
git add docs/id-based-pipeline/
git commit -m "feat: add IdBasedPipeline section (overview and examples)"
```

---

## Task 8: CLI Reference section

**Files:**
- Create: `docs/cli/init.md`
- Create: `docs/cli/new.md`
- Create: `docs/cli/run.md`
- Create: `docs/cli/build.md`
- Create: `docs/cli/deploy.md`
- Create: `docs/cli/check.md`
- Create: `docs/cli/test.md`

- [ ] **Step 1: Write `docs/cli/init.md`**

```markdown
---
sidebar_position: 1
---

# reflowfy init

Initialize a new Reflowfy project directory with sample pipelines, components, and Docker configurations.

## Usage

```bash
reflowfy init [PATH] [--name NAME]
```

## Arguments & Options

| Argument/Option | Default | Description |
|---|---|---|
| `PATH` | `.` (current directory) | Directory to initialize |
| `--name NAME` | `my_pipeline` | Name for the generated sample pipeline |

## Examples

```bash
# Initialize in a new directory
reflowfy init my_project
cd my_project

# Initialize in the current directory
reflowfy init

# With a custom first pipeline name
reflowfy init my_project --name user_sync
```

## What It Creates

```
my_project/
├── pipelines/
│   └── my_pipeline.py      ← sample pipeline
├── sources/
│   └── __init__.py
├── destinations/
│   └── __init__.py
├── transformations/
│   └── __init__.py
├── queries/
│   └── __init__.py
├── .env                    ← environment variables template
└── docker-compose.yml      ← local dev stack
```

## Next Step

```bash
cd my_project
reflowfy test my_pipeline
```
```

- [ ] **Step 2: Write `docs/cli/new.md`**

```markdown
---
sidebar_position: 2
---

# reflowfy new

Scaffold new Reflowfy components — pipelines, sources, destinations, or transformations.

## Usage

```bash
reflowfy new pipeline NAME
reflowfy new source NAME
reflowfy new destination NAME
reflowfy new transformation NAME
```

## Subcommands

| Subcommand | Creates | Location |
|---|---|---|
| `pipeline NAME` | Pipeline class | `pipelines/NAME.py` |
| `source NAME` | `@source` factory | `sources/NAME.py` |
| `destination NAME` | `@destination` factory | `destinations/NAME.py` |
| `transformation NAME` | `@transformation` factory | `transformations/NAME.py` |

## Examples

```bash
# Create a new pipeline
reflowfy new pipeline user_sync
# → creates pipelines/user_sync.py with class UserSyncPipeline

# Create a reusable source
reflowfy new source production_elastic
# → creates sources/production_elastic.py

# Create a reusable destination
reflowfy new destination data_warehouse
# → creates destinations/data_warehouse.py

# Create a transformation
reflowfy new transformation flatten_json
# → creates transformations/flatten_json.py
```

## Generated Pipeline

Running `reflowfy new pipeline user_sync` creates:

```python
# pipelines/user_sync.py
from reflowfy import AbstractPipeline, PipelineParameter, BaseTransformation

class UserSyncPipeline(AbstractPipeline):
    """UserSyncPipeline pipeline."""
    name = "user_sync"
    rate_limit = 50

    def define_parameters(self):
        return [
            # PipelineParameter(name="param", required=True, description="..."),
        ]

    def define_source(self, runtime_params):
        # from reflowfy import elastic_source
        # return elastic_source(url="http://elasticsearch:9200", index="my-index")
        pass

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        # from reflowfy import kafka_destination
        # return kafka_destination(bootstrap_servers="kafka:9092", topic="output")
        pass
```
```

- [ ] **Step 3: Write `docs/cli/run.md`**

```markdown
---
sidebar_position: 3
---

# reflowfy run

Start the full Reflowfy stack (API, ReflowManager, Workers, Kafka, PostgreSQL) using Docker Compose.

## Usage

```bash
reflowfy run [OPTIONS]
```

## Options

| Option | Description |
|---|---|
| `--build` | Rebuild Docker images before starting |
| `-d`, `--detach` | Run in background (detached mode) |

## Examples

```bash
# First-time start (build images)
reflowfy run --build

# Start in background
reflowfy run -d

# Start with rebuild in background
reflowfy run --build -d

# Stop the stack
docker compose down
```

## What Starts

| Service | Port | Description |
|---|---|---|
| API | 8000 | FastAPI entry point |
| ReflowManager | 8001 | Pipeline orchestrator |
| Kafka | 9092 | Job queue |
| PostgreSQL | 5432 | State storage |
| Workers | — | KEDA-autoscaled consumers |

## Trigger a Pipeline After Starting

```bash
curl -X POST http://localhost:8001/run \
  -H "Content-Type: application/json" \
  -d '{"pipeline_name": "my_pipeline", "runtime_params": {}}'
```
```

- [ ] **Step 4: Write `docs/cli/build.md`**

```markdown
---
sidebar_position: 4
---

# reflowfy build

Build Docker images for the Reflowfy project without starting the stack.

## Usage

```bash
reflowfy build
```

## Example

```bash
reflowfy build
```

Use this to pre-build images in CI/CD pipelines before deploying:

```bash
# In CI
reflowfy build
reflowfy deploy
```
```

- [ ] **Step 5: Write `docs/cli/deploy.md`**

```markdown
---
sidebar_position: 5
---

# reflowfy deploy

Deploy the Reflowfy stack to OpenShift or Kubernetes.

## Usage

```bash
reflowfy deploy
```

## Prerequisites

1. Configure `.env` with your registry and cluster details:

```bash
REGISTRY=ghcr.io/myname
dataset=my-project
KAFKA_BOOTSTRAP_SERVERS=prod-kafka:9092
POSTGRES_URL=postgresql://user:pass@postgres:5432/reflowfy
```

2. Be authenticated to your container registry:

```bash
docker login ghcr.io
```

3. Have `kubectl` or `oc` configured with cluster access.

## What It Does

1. Builds Docker images
2. Pushes images to the configured registry
3. Applies Kubernetes/OpenShift manifests (Deployment, Service, KEDA ScaledObject)
4. Dynamically injects your `pipelines/`, `sources/`, `destinations/`, `transformations/` code into the containers

## Example

```bash
reflowfy build
reflowfy deploy
```

After deploy, trigger pipelines via the API service URL configured in your cluster.
```

- [ ] **Step 6: Write `docs/cli/check.md`**

```markdown
---
sidebar_position: 6
---

# reflowfy check

Check whether required services (Kafka, PostgreSQL, API) are running and reachable.

## Usage

```bash
reflowfy check
```

## Example

```bash
reflowfy check
```

Output when all services are up:

```
✅ Kafka is reachable at kafka:9092
✅ PostgreSQL is reachable at localhost:5432
✅ ReflowManager API is up at http://localhost:8001
```

Output when a service is down:

```
❌ Kafka is not reachable at kafka:9092
   → Is the stack running? Try: reflowfy run -d
```

## When to Use

Run `reflowfy check` before triggering pipelines to diagnose connection issues without reading logs.
```

- [ ] **Step 7: Write `docs/cli/test.md`**

```markdown
---
sidebar_position: 7
---

# reflowfy test

Run a pipeline locally in single-process mode without Kafka, Docker, or any external services (other than the pipeline's own source/destination).

## Usage

```bash
reflowfy test PIPELINE_NAME [--params JSON] [--dry-run] [--limit N]
```

## Arguments & Options

| Argument/Option | Description |
|---|---|
| `PIPELINE_NAME` | Name of the pipeline to run (must match `name` attribute) |
| `--params JSON` | JSON string of runtime parameters |
| `--dry-run` | Run transformations without sending to destination |
| `--limit N` | Limit source to N records (for quick testing) |

## Examples

```bash
# Run with no parameters
reflowfy test my_pipeline

# Run with parameters
reflowfy test user_sync --params '{"env": "dev", "uppercase": true}'

# Dry run (no destination output)
reflowfy test my_pipeline --dry-run

# Limit to first 100 records
reflowfy test my_pipeline --limit 100

# Combine options
reflowfy test filtered_logs --params '{"level": "ERROR"}' --limit 50
```

## How It Works

`reflowfy test` runs the pipeline in **local mode**:

1. Discovers and registers all pipelines in your `pipelines/` directory
2. Calls `define_source().fetch(runtime_params, limit=N)` — returns records directly
3. Applies transformations in order
4. Calls `define_destination().send(records)` (unless `--dry-run`)
5. Prints results to terminal

No Kafka, no Docker, no PostgreSQL needed.

## Testing IdBasedPipeline

Pass `ids` in `--params`:

```bash
reflowfy test user_records --params '{"ids": [1, 2, 3]}'
```
```

- [ ] **Step 8: Verify build**

```bash
cd /home/kofli/git-repos/reflowfy-docs
npm run build 2>&1 | grep -E "error|Error|SUCCESS"
```

Expected: `[SUCCESS]`.

- [ ] **Step 9: Commit**

```bash
git add docs/cli/
git commit -m "feat: add CLI Reference section (init, new, run, build, deploy, check, test)"
```

---

## Task 9: Deployment section

**Files:**
- Create: `docs/deployment/docker-compose.md`
- Create: `docs/deployment/kubernetes.md`

- [ ] **Step 1: Write `docs/deployment/docker-compose.md`**

```markdown
---
sidebar_position: 1
---

# Docker Compose (Local)

The `docker-compose.yml` generated by `reflowfy init` starts the full Reflowfy stack locally for development and testing.

## Start the Stack

```bash
# First time: build images
reflowfy run --build

# Subsequent starts
reflowfy run -d

# Or directly with docker compose
docker compose up --build
```

## Services

| Service | Port | Description |
|---|---|---|
| `api` | 8000 | FastAPI entry point (pipeline discovery) |
| `reflow_manager` | 8001 | Orchestrator — rate limiting, job dispatch |
| `worker` | — | Job consumer (KEDA-scaled in production) |
| `kafka` | 9092 | Job queue |
| `postgres` | 5432 | State storage and checkpoints |

## Environment Variables

Configure via `.env` at project root:

```bash
# Kafka
KAFKA_BOOTSTRAP_SERVERS=kafka:9092
KAFKA_TOPIC=reflow.jobs
KAFKA_GROUP_ID=reflowfy-workers

# PostgreSQL
POSTGRES_URL=postgresql://postgres:postgres@postgres:5432/reflowfy

# API
API_HOST=0.0.0.0
API_PORT=8000

# ReflowManager
REFLOW_MANAGER_HOST=0.0.0.0
REFLOW_MANAGER_PORT=8001
```

## Stop the Stack

```bash
docker compose down

# Remove volumes (wipe PostgreSQL state)
docker compose down -v
```

## Check Service Health

```bash
reflowfy check
```

Or directly:

```bash
curl http://localhost:8001/health
```
```

- [ ] **Step 2: Write `docs/deployment/kubernetes.md`**

```markdown
---
sidebar_position: 2
---

# Kubernetes / KEDA

Reflowfy is designed for Kubernetes-native deployment with KEDA autoscaling.

## Prerequisites

- Kubernetes cluster (or OpenShift)
- KEDA installed (`helm install keda kedacore/keda`)
- Container registry access
- `kubectl` or `oc` authenticated

## Configure `.env`

```bash
REGISTRY=ghcr.io/your-org
dataset=my-reflowfy-project
KAFKA_BOOTSTRAP_SERVERS=kafka.prod.example.com:9092
POSTGRES_URL=postgresql://user:pass@postgres:5432/reflowfy
```

## Deploy

```bash
reflowfy build
reflowfy deploy
```

This:
1. Builds and pushes Docker images to `$REGISTRY/$dataset`
2. Applies Kubernetes manifests for API, ReflowManager, and Workers
3. Creates a KEDA `ScaledObject` that autoscales workers from 0 to N based on Kafka lag

## Architecture on Kubernetes

```
Internet
  ↓
Ingress → API Service (port 8000)
                ↓
         ReflowManager (port 8001)
                ↓
         Kafka Topic (reflow.jobs)
                ↓
         Worker Deployment (KEDA-autoscaled)
                ↓
         Destinations (Kafka, API, etc.)
```

## KEDA Autoscaling

Workers scale based on Kafka consumer group lag:
- **0 workers** when the queue is empty
- **N workers** as lag grows (configurable max)

```yaml
# KEDA ScaledObject (generated by reflowfy deploy)
apiVersion: keda.sh/v1alpha1
kind: ScaledObject
metadata:
  name: reflowfy-worker-scaler
spec:
  scaleTargetRef:
    name: reflowfy-worker
  minReplicaCount: 0
  maxReplicaCount: 20
  triggers:
    - type: kafka
      metadata:
        bootstrapServers: kafka:9092
        consumerGroup: reflowfy-workers
        topic: reflow.jobs
        lagThreshold: "10"
```

## Monitor Pipelines

Check execution status:

```bash
curl http://your-reflow-manager-url/executions
```

Check dead-letter queue:

```bash
curl http://your-reflow-manager-url/dlq
```
```

- [ ] **Step 3: Verify final build**

```bash
cd /home/kofli/git-repos/reflowfy-docs
npm run build 2>&1 | tail -20
```

Expected: `[SUCCESS] Generated static files in "build"` with no errors.

- [ ] **Step 4: Final commit**

```bash
git add docs/deployment/
git commit -m "feat: add Deployment section (Docker Compose and Kubernetes/KEDA)"
```

---

## Task 10: Final verification

- [ ] **Step 1: Full build check**

```bash
cd /home/kofli/git-repos/reflowfy-docs
npm run build 2>&1
```

Expected: `[SUCCESS]` with no broken links, no MDX parse errors.

- [ ] **Step 2: Dev server smoke test**

```bash
npm run start -- --no-open &
sleep 8
curl -s http://localhost:3000/ | grep -i "reflowfy"
kill %1
```

Expected: HTML response containing "Reflowfy".

- [ ] **Step 3: Final commit**

```bash
git add -A
git status
git commit -m "docs: complete reflowfy Docusaurus documentation template"
```
