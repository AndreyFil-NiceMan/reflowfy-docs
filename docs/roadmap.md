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

## ✅ Shipped — v1.0

Available today and documented across this site.

- **Kafka-native scale** — every pipeline run is a Kafka message; workers scale from 0 → N on queue lag with KEDA.
- **Built-in connectors** — sources for Elasticsearch, SQL, REST APIs, and S3; destinations for Kafka, HTTP webhooks, and Console.
- **One-command deploy** — `reflowfy deploy` builds Docker images, pushes to your registry, and applies Kubernetes manifests with KEDA autoscaling.
- **ID-based pipelines** — process records incrementally with offsets checkpointed in PostgreSQL, so restarts resume exactly where they left off.
- **DLQ + backpressure** — Reflowfy works as a managed dead-letter queue with delayed retries, and destination health checks reschedule runs when downstream consumers fall behind.

## 🛠️ Next — in progress

The current focus areas.

- **Web UI** — a browser interface to investigate failed pipelines, trigger runs on demand, and configure pipelines on the go.
- **RabbitMQ destination** — RabbitMQ as a destination connector.
- **WebSphere MQ (WMQ) destination** — enterprise WMQ destination connector.
- **S3 connector** — finishing and polishing S3 support.
- **SQL connector** — finishing and polishing SQL support.

## 🧭 Planned — later

On the horizon, not yet scheduled.

- **Prometheus / Grafana metrics export** — export pipeline metrics (throughput, consumer lag, success/fail rates) to Prometheus and Grafana for monitoring and dashboards.
- **More sources & destinations** — continued growth of the connector catalog.

---

Have a connector or feature you'd like to see? Open an issue or discussion on
[GitHub](https://github.com/AndreyFil-NiceMan/reflowfy).
