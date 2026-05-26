---
sidebar_position: 1
---

# Pipeline Basics

A pipeline is the top-level unit of work in Reflowfy. It wires together three things:

```
Source → Transformations → Destination
```

Every run of a pipeline is called an **execution**. Reflowfy dispatches jobs to Kafka, and workers pick them up and execute them independently.

## How a Pipeline Runs

1. **Source** fetches a batch of records
2. **Transformations** are applied in order — each function receives the full record list and returns it modified
3. **Destination** receives the final record list and writes it (Kafka topic, HTTP endpoint, console, etc.)

## Two Types of Pipelines

Reflowfy has two pipeline types. **In almost every case you will use `AbstractPipeline`.**

### AbstractPipeline — the default

[`AbstractPipeline`](./abstract-pipeline) is the standard pipeline type for any data source that Reflowfy can paginate on its own — Elasticsearch, SQL, paginated APIs, S3. You define a source, transformations, and a destination. Reflowfy handles pagination, job creation, and parallel execution automatically.

Use it for:
- Scheduled syncs (cron-triggered, fully automated)
- Paginating large datasets (Elasticsearch scroll, SQL offset, cursor-based APIs)
- Anything that should run without manual intervention

This is the right choice 95% of the time.

### IdBasedPipeline — narrow, manual use only

[`IdBasedPipeline`](./id-based-pipeline) is a specialized type for one specific situation: you have a **list of IDs you already know**, you trigger the pipeline **manually**, and each ID needs its own isolated source call (e.g. `GET /users/{id}/records`).

Reflowfy creates one job per ID (or per batch of IDs) and processes them in parallel. The IDs must be passed explicitly in `runtime_params` at trigger time .

Use `IdBasedPipeline` only when you are triggering the pipeline manually via HTTP with a known list of IDs.

## Key Concepts

**`runtime_params`** — a dict passed into every method. Contains user-supplied parameters plus execution context keys (`execution_id`, `batch_id`, `pipeline_name`, `created_at`). Transformations can write into it to pass data to the next step custom fields.

**`rate_limit`** — caps how many jobs per second the dispatcher sends to Kafka

**`schedule`** — a cron expression that triggers the pipeline automatically (e.g. `"0 6 * * *"`). Only supported on `AbstractPipeline`.

**`dry_run`** — transformations execute normally but the destination receives nothing. Use it to validate logic without side effects.

## See Also

- [AbstractPipeline](./abstract-pipeline) — full reference for standard pipelines
- [IdBasedPipeline](./id-based-pipeline) — full reference for per-ID fan-out
- [Execution Modes](/core-concepts/execution-modes) — local vs distributed
