---
sidebar_position: 4
---

# Configuration (`.env`)

`reflowfy init` scaffolds a `.env` file at your project root. It holds all the **deployment
configuration** for your stack — the container registry, Kubernetes namespace, Kafka, the
database, worker scaling, and KEDA autoscaling.

## Purpose

This file is read by `reflowfy build` and `reflowfy deploy`. Those commands use it to build
and push your images and to render the Helm chart that deploys the API, ReflowManager,
Workers, Kafka, and Postgres.

A few things to know:

- **It's deployment config, not application logic.** Your pipelines, sources, and
  transformations live in code (`pipelines/`, `sources/`, …) — `.env` only describes *where*
  and *how* the stack is deployed.
- **CLI flags override `.env`.** Every variable below has an equivalent `reflowfy deploy`
  flag (e.g. `--registry`, `--namespace`, `--keda`). A flag, when passed, takes precedence
  over the value in `.env`.
- **Keep secrets out of git.** This file can contain credentials
  (`KAFKA_SASL_PASSWORD`, `DATABASE_URL`), so it should stay git-ignored.

## Registry

Used by `reflowfy build` and `reflowfy deploy` to tag and push images.

| Variable | Default | Description |
|---|---|---|
| `REGISTRY` | _(required)_ | Container registry host, e.g. `default-route-openshift-image-registry.apps.example.com` or `ghcr.io/your-org` |
| `PROJECT` | `reflowfy` | Project/namespace segment used in image tags (`$REGISTRY/$PROJECT/reflowfy-api`) |
| `PYTHON_IMAGE` | `python:3.11-slim` | Base Python image for all built components |
| `IMAGE_TAG` | _(blank)_ | Custom tag for the Reflowfy components (api, worker, manager). Blank uses the current package version. |

## Kubernetes / OpenShift

| Variable | Default | Description |
|---|---|---|
| `NAMESPACE` | `reflowfy` | Kubernetes namespace to deploy into |
| `IMAGE_PULL_SECRET` | _(blank)_ | Name of an `imagePullSecret` for pulling from a private registry (e.g. `my-registry-secret`) |

## Kafka

Connection and (optional) SASL authentication for the job queue.

| Variable | Default | Description |
|---|---|---|
| `KAFKA_BOOTSTRAP_SERVERS` | `localhost:9092` | Kafka broker address(es) |
| `KAFKA_TOPIC` | `reflow.jobs` | Topic used for dispatching jobs |
| `KAFKA_GROUP_ID` | `reflowfy-workers` | Consumer group ID for the workers |
| `KAFKA_SASL_ENABLED` | `true` | Enable SASL authentication. Set to `false` (or deploy with `--no-kafka-sasl`) to disable. |
| `KAFKA_SECURITY_PROTOCOL` | `SASL_PLAINTEXT` | Security protocol when SASL is enabled |
| `KAFKA_SASL_MECHANISM` | `SCRAM-SHA-256` | SASL mechanism |
| `KAFKA_SASL_USERNAME` | `reflowfy` | SASL username |
| `KAFKA_SASL_PASSWORD` | `reflowfy` | SASL password — used to create the chart-managed `kafka-sasl` secret |
| `KAFKA_SASL_EXISTING_SECRET` | _(blank)_ | Name of a pre-created secret to use instead. When set, the chart-generated secret is skipped. |

## Database

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `postgresql://reflowfy:reflowfy@localhost:5432/reflowfy` | Postgres connection string. Used when `DEPLOY_POSTGRES=false`. |
| `DEPLOY_POSTGRES` | `true` | Deploy a Postgres instance as part of the stack. Set to `false` to use an external database from `DATABASE_URL`. |
| `POSTGRES_IMAGE` | `postgres:15-alpine` | Postgres image (when `DEPLOY_POSTGRES=true`) |
| `PGADMIN_IMAGE` | `dpage/pgadmin4:latest` | pgAdmin image |

## Worker

| Variable | Default | Description |
|---|---|---|
| `WORKERS` | `1` | Number of worker replicas. Applies only when KEDA is disabled (`KEDA_ENABLED=false`). |

## KEDA Autoscaling

When enabled, KEDA scales workers based on Kafka consumer-group lag instead of a fixed
`WORKERS` count.

| Variable | Default | Description |
|---|---|---|
| `KEDA_ENABLED` | `false` | Enable KEDA autoscaling for workers |
| `KEDA_MIN_REPLICAS` | `0` | Minimum worker replicas (scale-to-zero when the queue is empty) |
| `KEDA_MAX_REPLICAS` | `100` | Maximum worker replicas as lag grows |
| `KEDA_LAG_THRESHOLD` | `10` | Kafka consumer lag per replica that triggers scale-up |
| `BUSYBOX_IMAGE` | `busybox:1.36` | Init-container image used for dependency checks |

## See Also

- [`reflowfy init`](/cli/init) — generates this file
- [`reflowfy deploy`](/cli/deploy) — consumes it (flags override `.env` values)
- [Kubernetes / KEDA](/deployment/kubernetes) — full deployment walkthrough
