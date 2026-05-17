---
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
