---
id: roadmap
title: Roadmap
sidebar_label: Roadmap
sidebar_position: 2
description: What's shipped in Reflowfy today, what's being built next, and what's planned.
---

# Roadmap

Where Reflowfy is headed — what's available today, what we're actively building, and what's
on the horizon. This is a living document; priorities may shift as the project grows.

## ✅ Shipped — v1.1 (current: 1.1.14)

Available today and documented across this site.

- **Kafka-native scale** — every job is a Kafka message; workers scale from 0 → N on queue lag with KEDA. Workers fetch their own slice of the source, so no records travel through Kafka.
- **Built-in connectors** — sources for Elasticsearch (snapshot or range windows), SQL (bound-parameter templates), REST APIs and S3; destinations for Kafka, HTTP APIs and Console — plus [custom sources](sources/custom-sources.md).
- **One-command deploy** — `reflowfy deploy` builds Docker images, pushes to your registry, and applies Helm charts with KEDA autoscaling.
- **Push pipelines** — [`PushPipeline`](core-concepts/pipelines/push-pipeline.md) takes the records (or the keys to look up) in the `/run` request body and splits them into jobs. Replaces `IdBasedPipeline`.
- **Typed pipelines** — parameters declared once as a `TypedDict` drive validation, defaults, CLI prompts and the OpenAPI routes; [typed records](core-concepts/pipelines/typed-records.md) can be validated at runtime.
- **Per-record and async steps** — `@transformation(per_record=True)` and `async def` steps with bounded concurrency, timeouts and `on_error="skip"`; [`SkipRecord` / `SkipJob`](core-concepts/skipping.md) with reasons.
- **Routing and fan-out** — [`@destination(per_record=True)`](destinations/per-record-destinations.md) and `fan_out(...)` send each record to its own (or several) destinations over shared, pooled connections.
- **Reliability** — job leases and heartbeats, pause / resume / cancel / retry-failed, [step and job retries](operations/retries.md), and [content deduplication](operations/deduplication.md) across executions.
- **Chaining** — [`start_pipeline`, `pipeline_destination` and lifecycle hooks](operations/chaining.md) start child runs once a job or an execution finishes.
- **Scheduling** — cron [schedules](operations/scheduling.md) that can be paused and resumed, and a "run later" queue.
- **Observability** — structured logs (optionally shipped to Elasticsearch), Prometheus metrics and per-job stats, see [Observability](operations/observability.md).
- **Testing** — [`reflowfy.testing`](testing/testing-pipelines.md), recorded HTTP cassettes, fixtures and a pytest plugin; `reflowfy test` previews a pipeline locally.
- **Secrets and auth** — [`secret("ENV")`](core-concepts/secrets-and-auth.md) keeps credentials out of the database; an optional bearer token protects the API.
- **Agent docs** — `reflowfy skill install` points coding agents at this site's MCP server (the docs image), so they always read the current reference.

## 🛠️ Next — in progress

The current focus areas.

- **Web UI** — a browser interface to investigate failed pipelines, trigger runs on demand, and configure pipelines on the go.
- **RabbitMQ destination** — RabbitMQ as a destination connector.
- **WebSphere MQ (WMQ) destination** — enterprise WMQ destination connector.

## 🧭 Planned — later

On the horizon, not yet scheduled.

- **Grafana dashboards** — ready-made dashboards for the Prometheus metrics Reflowfy already exports.
- **More sources & destinations** — continued growth of the connector catalog.

---

Have a connector or feature you'd like to see? Open an issue or discussion on
[GitHub](https://github.com/AndreyFil-NiceMan/reflowfy).
