---
sidebar_position: 5
---

# Execution Modes

Reflowfy has two execution modes: **local** for development and **distributed** for production.

## Local Mode

There are two ways to run locally:

### `reflowfy test` — CLI testing

Runs a single pipeline directly in the terminal without Docker. The fastest way to verify logic during development.

```bash
reflowfy test my_pipeline.py
```

Best for: development iteration, CI, unit testing, dry runs.

### `reflowfy run` — local stack

Starts the local stack via Docker Compose: Reflowfy API, ReflowManager, and PostgreSQL. ReflowManager executes jobs directly — no Kafka, no workers.

```
┌─────────────┐
│  POST /run  │
└──────┬──────┘
       │
┌──────▼──────┐
│ Reflowfy API│
└──────┬──────┘
       │
┌──────▼──────────────┐
│    ReflowManager    │
│  (executes directly)│
└──────┬──────────────┘
       │
┌──────▼──────┐
│  PostgreSQL │
│   (state)   │
└─────────────┘
```

```bash
reflowfy run --build   # first time (builds images)
reflowfy run -d        # subsequent starts (background)
```

Once running, trigger pipelines via API (Swagger UI):

**What happens:**
1. Reflowfy API receives the run request
2. ReflowManager executes the job directly (source → transformations → destination)
3. Execution state is saved to PostgreSQL

Best for: full local E2E testing before deploying.

## Distributed Mode

In distributed mode, jobs are dispatched to Kafka and processed by an autoscaled worker pool.

```
POST /run
  ↓
Reflowfy API
  ↓
ReflowManager — rate-limited dispatch
  ↓
Kafka Topic (reflow.jobs)
  ↓
Worker Pool (KEDA-autoscaled)
  ↓
PostgreSQL (execution state)
```

Use `reflowfy deploy` to deploy:

```bash
reflowfy deploy --env prod
```

**What happens:**
1. ReflowManager dispatches jobs to the `reflow.jobs` Kafka topic
2. Workers consume jobs, apply transformations, send to destination
3. KEDA autoscales workers from 0 to N based on Kafka lag
4. Execution state tracked in PostgreSQL

Best for: production, large datasets, parallel processing at scale.

## Choosing a Mode

| | `reflowfy test` | `reflowfy run` | `reflowfy deploy` |
|---|---|---|---|
| Docker required | No | Yes | Yes (remote) |
| Kafka required | No | No | Yes |
| Job execution | In-process | ReflowManager | Kafka workers |
| Scale | Single process | Single node | Autoscaled (KEDA) |
| Use for | Dev, CI, dry runs | Local E2E testing | Production |
