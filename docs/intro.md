---
sidebar_position: 1
---

# Introduction

**Reflowfy** is a horizontally scalable data movement and transformation framework.

It enables you to build pipelines that fetch data from sources (Elasticsearch, SQL, REST APIs, S3), apply custom transformations, and send results to destinations (Kafka, HTTP webhooks and MQ) — with millions+ record scalability powered by Apache Kafka and KEDA autoscaling.

## Architecture

```mermaid
flowchart TB
    Client["API Clients<br/>(REST requests)"]
    External["External Service"]

    subgraph Manager["Reflow Manager"]
        API["REST API"]
        DLQ["DLQ API<br/>/dlq/schedule"]
    end

    PG[("PostgreSQL<br/>execution state<br/>+ rate limiting")]
    Kafka{{"Apache Kafka<br/>job topics"}}
    KEDA["KEDA Operator<br/>(scales on lag)"]

    subgraph Workers["Workers — scaled 0..N"]
        W1["Worker"]
        W2["Worker"]
    end

    Dest["Destinations<br/>(Kafka / HTTP / MQ)"]

    Client -->|"submit pipeline run"| API
    External -->|"re-trigger failed jobs"| DLQ
    API <-->|"persist state &<br/>check rate limits"| PG
    DLQ <--> PG
    API -->|"publish jobs"| Kafka
    Kafka -.->|"monitors consumer lag"| KEDA
    KEDA -->|"scale 0..N"| Workers
    Kafka -->|"consume jobs"| Workers
    Workers -->|"send records"| Dest
```

**Flow:**

1. **API clients** submit pipeline runs to the **Reflow Manager**'s REST API.
2. The Reflow Manager persists **execution state** and enforces **rate limiting** in **PostgreSQL**.
3. It publishes per-batch jobs to **Apache Kafka**.
4. The **KEDA operator** watches Kafka consumer lag and **scales workers from 0 to N** to match the backlog.
5. **Workers** consume jobs, run the pipeline (source → transformations → destination), and write to **destinations**.
6. **External services** can re-trigger failed work through the Reflow Manager's **DLQ API** (`/dlq/schedule`), which schedules retries (also used by the Kafka [lag guard](/destinations/kafka#consumer-lag-health-check)).

:::note You provide the Kafka topic
Reflowfy does not create a topic for you — you must provide the **Kafka topic** that jobs are published to and consumed from (`--kafka-topic` / `KAFKA_TOPIC`). Make sure it exists on your broker before running pipelines.
:::

## Why Reflowfy?

| Problem | Reflowfy Solution |
|---|---|
| Custom scripts don't scale | Kafka-backed workers scale from 0 to N automatically |
| external services integration complexity | handling external services for you |
| Hard to test pipelines locally | Local execution mode needs no Kafka or Kubernetes |
| K8s deployment is complex | `reflowfy deploy` handles the full stack |

## Key Concepts

- **Pipeline** — connects a source to transformations to a destination
- **Source** — where data comes from (Elasticsearch, SQL, API, S3)
- **Destination** — where data goes (Kafka, HTTP API, Console)
- **Transformation** — batch processing step applied between source and destination

## Quick Navigation

- **New to Reflowfy?** → [Installation](/getting-started/installation)
- **Want to understand how it works?** → [Core Concepts](/core-concepts/pipelines/pipeline-basics)
- **Looking for a specific connector?** → [Sources Reference](/sources/elasticsearch) or [Destinations Reference](/destinations/kafka)
- **Need the CLI?** → [CLI Reference](/cli/init)
