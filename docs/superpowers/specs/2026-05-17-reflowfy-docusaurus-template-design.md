# Reflowfy Docusaurus Docs Template — Design Spec

**Date:** 2026-05-17  
**Repo:** `/home/kofli/git-repos/reflowfy-docs`  
**Source codebase:** `/home/kofli/git-repos/reflowfy` (dev branch)

---

## 1. Goal

Build a fully functional Docusaurus 3 documentation site for Reflowfy — a horizontally scalable, Kafka-based data movement and transformation framework. Target audience: external open-source developers discovering Reflowfy for the first time.

---

## 2. Tech Stack

- **Docusaurus 3** (latest, TypeScript config)
- **Node.js / npm** for package management
- Dark mode enabled by default
- Algolia search-ready (config placeholder in `docusaurus.config.ts`)
- GitHub edit link pointing to the `dev` branch of the reflowfy repo

---

## 3. Repository File Structure

```
reflowfy-docs/
├── docs/
│   ├── intro.md
│   ├── getting-started/
│   │   ├── installation.md
│   │   ├── quick-start.md
│   │   └── project-structure.md
│   ├── core-concepts/
│   │   ├── pipelines.md
│   │   ├── sources.md
│   │   ├── destinations.md
│   │   ├── transformations.md
│   │   └── execution-modes.md
│   ├── sources/
│   │   ├── elasticsearch.md
│   │   ├── sql.md
│   │   ├── api.md
│   │   └── s3.md
│   ├── destinations/
│   │   ├── kafka.md
│   │   ├── api.md
│   │   └── console.md
│   ├── id-based-pipeline/
│   │   ├── overview.md
│   │   └── examples.md
│   ├── cli/
│   │   ├── init.md
│   │   ├── new.md
│   │   ├── run.md
│   │   ├── build.md
│   │   ├── deploy.md
│   │   ├── check.md
│   │   └── test.md
│   └── deployment/
│       ├── docker-compose.md
│       └── kubernetes.md
├── src/
│   ├── css/custom.css
│   └── pages/index.tsx
├── static/img/
├── docusaurus.config.ts
├── sidebars.ts
└── package.json
```

---

## 4. Sidebar Structure

```
Introduction
Getting Started
  ├── Installation
  ├── Quick Start
  └── Project Structure
Core Concepts
  ├── Pipelines
  ├── Sources
  ├── Destinations
  ├── Transformations
  └── Execution Modes
Sources Reference
  ├── Elasticsearch
  ├── SQL
  ├── HTTP API (Paginated)
  └── S3
Destinations Reference
  ├── Kafka
  ├── HTTP API (Webhooks)
  └── Console
IdBasedPipeline
  ├── Overview
  └── Examples
CLI Reference
  ├── reflowfy init
  ├── reflowfy new
  ├── reflowfy run
  ├── reflowfy build
  ├── reflowfy deploy
  ├── reflowfy check
  └── reflowfy test
Deployment
  ├── Docker Compose
  └── Kubernetes / KEDA
```

---

## 5. Content Strategy

### Page Templates

**Concept pages** (Core Concepts section):
1. One-paragraph plain-language explanation
2. Architecture diagram or flow (Mermaid or ASCII)
3. Minimal code snippet showing the pattern
4. Links to relevant reference pages

**Connector reference pages** (Sources / Destinations sections):
1. What it does (2–3 sentences)
2. Config options table (parameter | type | default | description)
3. Full working example — sourced from `tests/e2e/` or `examples/` in the reflowfy repo
4. Common patterns / gotchas

**CLI pages:**
1. Command signature
2. Flags/options table
3. Examples

### Code Example Sources
- `tests/e2e/` — real working examples for every connector
- `examples/` — simple end-to-end pipeline examples  
- `pipelines/` — real pipeline patterns (e.g. `api_example_pipeline.py`, `elastic_test_pipeline.py`)

### Landing Page (`src/pages/index.tsx`)
- Hero: tagline + "Get Started" CTA button
- 3 feature cards: **Modern DX** / **Horizontally Scalable** / **Kubernetes-Native**
- Minimal, fast-loading

---

## 6. Key Content Per Section

### Getting Started / Quick Start
Covers the full CLI-driven flow:
```bash
pip install reflowfy
reflowfy init my_project
cd my_project
reflowfy run --build
```
Then showing how to trigger the first pipeline via HTTP.

### Core Concepts / Pipelines
Explains `AbstractPipeline` — the four methods (`define_parameters`, `define_source`, `define_transformations`, `define_destination`), auto-registration via `name` attribute, `rate_limit`.

### Sources Reference
Each connector page explains: pagination strategy, Jinja2 parameter injection, health check option, config fields. Code examples taken from e2e tests (e.g. `test_decorator_components.py`, `sources/__init__.py` in e2e).

### Destinations Reference
Each page explains: retry policy, health check option, batching behavior. Examples from e2e `destinations/__init__.py`.

### IdBasedPipeline
Dedicated section with overview of `IdBasedPipeline`, the `ids` parameter, `ids_batch_size`, and fan-out patterns. Examples from `tests/e2e/test_id_based_pipeline.py`.

### CLI Reference
One page per command. Each documents all flags sourced from `reflowfy/cli/commands/` source files: `init_cmd.py`, `new_cmd.py`, `run.py`, `build.py`, `deploy.py`, `check.py`, `test.py`.

---

## 7. Out of Scope

- Algolia search keys (placeholder config only — user fills in)
- Versioned docs
- Internationalization
- API auto-generation from docstrings

---

## 8. Success Criteria

- `npm run start` works out of the box with no errors
- Every sidebar entry has a corresponding `.md` file with real content (not placeholder)
- All code examples are sourced from actual reflowfy tests/examples — no invented code
- A new developer can follow Getting Started → Quick Start and have a pipeline running
