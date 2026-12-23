---
sidebar_position: 2
---

# Kubernetes / KEDA

Reflowfy deploys to OpenShift, Rancher or any other Kubernetes cluster with a Helm chart that ships inside the package. In
the cluster the manager runs in `distributed` mode: jobs go to Kafka and a pool of workers,
optionally autoscaled by KEDA on consumer lag.

```mermaid
flowchart LR
    Client --> API["reflowfy-api<br/>:8000"] --> RM["reflowfy-reflow-manager<br/>:8001"]
    RM <--> PG[("PostgreSQL<br/>(chart or external)")]
    RM -->|reflow.jobs| K{{"Kafka<br/>(yours)"}}
    K --> W["reflowfy-worker x N"]
    W <--> PG
    KEDA["KEDA ScaledObject"] -.->|consumer lag| K
    KEDA -.->|scale 0..N| W
```

## Prerequisites

- A Kubernetes or OpenShift cluster, `kubectl` or `oc` logged in, and Helm 3. The namespace must
  exist.
- A container registry the cluster can pull from.
- A Kafka cluster, with the job topic created (default `reflow.jobs`). Its partition count is the
  most workers that can run jobs at once.
- [KEDA](https://keda.sh) installed in the cluster, if you want autoscaling.
- The Reflowfy base image loaded locally, to build your images
  (see [Installation](../getting-started/installation.md#the-base-image-for-docker-builds)).

## Deploy

Configure `.env` (see [Configuration](../getting-started/configuration.md)):

```bash
REGISTRY=registry.lab.local
PROJECT=data-team
NAMESPACE=data-team
KAFKA_BOOTSTRAP_SERVERS=kafka-1.prod:9092,kafka-2.prod:9092
KAFKA_SASL_USERNAME=reflowfy
KAFKA_SASL_PASSWORD=...
```

Then:

```bash
reflowfy build     # build and push the three images
reflowfy deploy    # helm upgrade --install reflowfy <bundled chart>
reflowfy check     # kubectl get pods for the release
```

`reflowfy deploy` installs the release `reflowfy` in `NAMESPACE`, sets the images to
`<registry>/<project>/reflowfy-<service>:<tag>` (tag: the installed Reflowfy version unless
`--tag`) with `pullPolicy: Always`, makes the API and manager Services `ClusterIP`, and
exposes them as the OpenShift Routes `reflowfy-api` and `reflowfy-manager`, or as an Ingress (below). Every deploy rolls
the pods, even with an unchanged tag. A stopping API or manager pod keeps answering for 5 seconds,
so the Route or Ingress can move to the new one first. See [`reflowfy deploy`](../cli/deploy.md) for every flag.

### Rancher and other Kubernetes clusters

`reflowfy deploy` targets OpenShift unless told otherwise. For Rancher (RKE2, K3s) or any other
cluster, set the platform and the DNS names to serve. `oc` is not needed.

A Service is reachable only inside the cluster. OpenShift has a router and makes a DNS name for each
Route, so nothing else is needed there. Other clusters have no Routes: they need an Ingress, served
by the cluster's ingress controller, and DNS names you choose.

```bash
# .env
DEPLOY_PLATFORM=kubernetes
INGRESS_API_HOST=reflowfy.apps.example.com
INGRESS_MANAGER_HOST=reflowfy-manager.apps.example.com
INGRESS_CLASS=nginx             # optional: the cluster's default class when blank
INGRESS_TLS_SECRET=apps-tls     # optional: an existing TLS secret, for https
```

```bash
kubectl config use-context my-rancher   # the kubeconfig Rancher gives you for the cluster
kubectl create namespace data-team      # once
reflowfy deploy
reflowfy check
```

Point both names at the cluster's ingress controller. What differs from an OpenShift deploy:

- One Ingress, `reflowfy`, serves the hosts you gave. A service without a host is reached with
  `kubectl port-forward`; the command prints the line.
- The chart's PostgreSQL pod gets an `fsGroup`, so it can write to its volume. OpenShift assigns
  one by itself.
- `--pg-route` is refused, because it creates an OpenShift Route. Use
  `kubectl port-forward svc/reflowfy-postgresql 5432:5432`.

The Ingress turns off ingress-nginx's 1 MB request limit, because the body of a `PushPipeline` run
holds every pushed record.

#### HTTPS

`INGRESS_TLS_SECRET` names a TLS secret in the deployment's namespace. Its certificate must cover both
hosts, by name or with a wildcard such as `*.apps.example.com`. Create it before the deploy:

```bash
kubectl create secret tls apps-tls -n data-team --cert=tls.crt --key=tls.key
```

If the secret does not exist, the deploy still succeeds, but the ingress controller answers with its
own self-signed certificate and clients refuse it. The deploy output warns about this.

ingress-nginx redirects `http://` to `https://` for these hosts. Traefik keeps answering plain
`http://` too, unless its `web` entry point is configured to redirect, so use the `https://` address
when you send the API token.

## What the chart deploys

| Resource | Notes |
|---|---|
| `reflowfy-api` Deployment + Service (8000) | Typed run routes, Swagger UI, the [web console](../operations/web-console.md) at `/ui`, `/health`, `/metrics`. |
| `reflowfy-reflow-manager` Deployment + Service (8001) | Planning, dispatch loop, schedules, recovery. `EXECUTION_MODE` is not set, so it runs `distributed`. |
| `reflowfy-worker` Deployment | Kafka consumers. `terminationGracePeriodSeconds: 120`. |
| `reflowfy` Ingress | With `ingress.apiHost` and/or `ingress.managerHost` set. |
| `ScaledObject` + `TriggerAuthentication` | With KEDA enabled (SASL credentials passed to KEDA's Kafka scaler). |
| PostgreSQL (Bitnami subchart) | When `postgresql.enabled` (`--deploy-postgres`, the default). |
| Secrets | Kafka SASL, API token, Elasticsearch log password, when given as values. |

Init containers (`busybox`) wait for PostgreSQL and Kafka before the services start. All
services discover your pipelines from `PIPELINE_MODULE` (default `pipelines`) at startup.

## Chart values

The values `reflowfy deploy` sets come from its flags. Anything else can be set by running the
`helm` command it prints, with your own `--set` or `-f values.yaml`.

| Value | Default | Description |
|---|---|---|
| `kafka.external.bootstrapServers` | `kafka:9092` | Brokers (`--kafka`). |
| `kafka.topic` / `kafka.groupId` | `reflow.jobs` / `reflowfy-workers` | Job topic and workers' group. |
| `kafka.sasl.enabled` | `true` | SASL; `mechanism` `SCRAM-SHA-256`, `securityProtocol` `SASL_PLAINTEXT`. |
| `kafka.sasl.username` / `password` / `existingSecret` | `reflowfy` / | Credentials, or a secret with `username` and `password` keys. |
| `postgresql.enabled` | `true` | Deploy PostgreSQL; `false` uses `postgresql.external.*` (host, port, database, username, password or `existingSecret`). |
| `postgresql.auth.*` | `reflowfy` | Chart PostgreSQL credentials (`--postgres-password` sets both passwords). |
| `postgresql.route.enabled` | `false` | OpenShift passthrough Route (needs TLS and a non-default password). |
| `api.replicaCount` / `reflowManager.replicaCount` | `1` | Replicas. |
| `worker.replicaCount` | `1` | Workers without KEDA (`--workers`). |
| `worker.terminationGracePeriodSeconds` | `120` | Time a stopping worker has to finish its current job. |
| `worker.jobTimeoutSeconds` | `0` | `JOB_TIMEOUT_SECONDS`: fail a job that runs longer; `0` is no limit. See [Job time limit](../operations/executions.md#job-time-limit). |
| `worker.keda.enabled` | `false` | KEDA autoscaling (`--keda`). |
| `worker.keda.minReplicaCount` / `maxReplicaCount` | `0` / `100` | Scale bounds. |
| `worker.keda.lagThreshold` | `10` | Lag per replica. |
| `worker.keda.pollingInterval` / `cooldownPeriod` | `10` / `60` | Seconds. |
| `*.resources` | api/manager 250m/256Mi to 1 CPU/1Gi; worker 250m/256Mi to 2 CPU/2Gi | Requests and limits. |
| `reflowManager.pipelineModule` | `pipelines` | `PIPELINE_MODULE`. |
| `reflowManager.logLevel` | `INFO` | `LOG_LEVEL`. |
| `observability.environment` | `production` | Log tag `service.environment`. |
| `observability.logDestination` | `both` | `stdout`, `elastic` or `both`. |
| `observability.elasticLog.*` | | `url`, `index`, `username`, `password` or `existingSecret`, `verifyCerts`, `caCerts`. |
| `observability.otel.endpoint` | _(empty)_ | OTLP endpoint for traces; empty disables. |
| `ingress.apiHost` / `ingress.managerHost` | _(empty)_ | Hosts the Ingress serves (`--api-host`, `--manager-host`). |
| `ingress.className` / `ingress.tlsSecret` / `ingress.annotations` | / / ingress-nginx body limit off | Ingress class, TLS secret and annotations. |
| `auth.apiToken` / `auth.existingSecret` / `auth.existingSecretKey` | / / `token` | API authentication, below. |
| `global.imagePullSecrets` | `[]` | Pull secrets (`--image-pull-secret`). |
| `podSecurityContext` / `securityContext` | `{}` | Pod and container security contexts. The images run as UID `10001`, GID `0`, so `runAsNonRoot: true` works. |
| `busybox.image` | `busybox:1.36` | Init-container image. |

## Run history in ClickHouse

Off by default. Point the manager at your ClickHouse (the chart never deploys one), after
making its tables with [`reflowfy analytics init`](../cli/analytics.md). With `reflowfy deploy`,
set `ANALYTICS_ENABLED`, `CLICKHOUSE_URL` and the rest in `.env`
([the list](../cli/deploy.md#run-history-and-telemetry)): each deploy sends them, and resets
values set by hand. With helm itself, the values are:

```yaml
clickhouse:
  endpoint: https://ch.internal:8443   # the HTTP interface
  database: reflowfy
  users:
    writer: reflowfy_writer            # INSERT and SELECT on the database
    reader: ''                         # SELECT only, for /analytics/*; empty = the writer reads
  writerPassword: change-me            # or existingSecret: a Secret with key writer-password
  readerPassword: ''                   # or key reader-password in existingSecret
  caSecret: ''                         # a Secret with key ca.crt, for a private CA
  cluster: ''                          # a replicated cluster
analytics:
  enabled: true
  retentionDays: 30
  maxHoldHours: 72
  maxRangeDays: 0                      # the longest range of one /analytics request; 0 = the retention
  queryTimeoutSeconds: 10
  maxResultRows: 100000
```

Only the reflow-manager gets the settings; `analytics.enabled` without `clickhouse.endpoint`
fails the render. See [Run history](../operations/history.md) and
[Reading the history](../operations/history-api.md).

## API authentication

Set a token and both the API and the manager require `Authorization: Bearer <token>` on every
route except `/health` and `/metrics` (so probes and Prometheus keep working). The API forwards
the token to the manager.

```bash
# In .env: the chart stores it in a secret named reflowfy-api-token
REFLOWFY_API_TOKEN=...

# Or reference a secret you manage, holding the token under the key "token"
REFLOWFY_API_TOKEN_SECRET=my-reflowfy-token
```

Keep it in `.env` (or pass `--api-token` / `--api-token-secret`) on every deploy: a token set on the
release by hand is reset by the next `reflowfy deploy`.
See [Secrets and auth](../core-concepts/secrets-and-auth.md).

## Your pipelines' environment variables

Credentials referenced with `secret("ENV")` are read from the environment of the process that
builds the source: the **manager** (which plans with the source) **and** the **workers**. Keep them
in `.env.pipelines` ([Secrets](../core-concepts/secrets-and-auth.md#where-the-variables-go)), make a
Secret of that file, and name the Secret when you deploy. Every service then gets its keys:

```bash
kubectl create secret generic reflowfy-pipelines -n <namespace> --from-env-file=.env.pipelines
reflowfy deploy --env-from-secret reflowfy-pipelines   # or PIPELINE_ENV_SECRET in .env
```

Write the values without quotes: `kubectl` keeps quotes as part of the value. After changing the
Secret, deploy again so the pods restart with the new values.

If you run the chart with `helm` yourself, set `extraEnvFrom` (a list of `envFrom` entries) or
`extraEnv` (a list of `env` entries). A variable Reflowfy sets itself wins over a key of the Secret.

## KEDA autoscaling

```bash
reflowfy deploy --keda --keda-min 0 --keda-max 20 --keda-lag-threshold 10
```

KEDA watches the lag of the workers' consumer group on the job topic and scales the worker
Deployment between the bounds: to zero when nothing is queued, up as jobs pile up. Workers
beyond the topic's partition count stay idle, so give the topic at least `--keda-max`
partitions. The manager keeps at most `MAX_IN_FLIGHT_JOBS` (1000) jobs dispatched per
execution, which bounds the lag one execution creates.

```bash
kubectl get scaledobject -n <namespace>
```

## Stopping workers safely

On SIGTERM (scale-down, rollout) a worker stops taking messages, finishes the job in hand, then
leaves the consumer group. A job longer than `terminationGracePeriodSeconds` (120 s) is killed;
once its lease expires (`JOB_RUNNING_LEASE_SECONDS`, 5 minutes) it is run again from the
start, re-sending what it had already written unless the pipeline deduplicates. A worker that
disappears without leaving the group holds its partitions for `KAFKA_SESSION_TIMEOUT_MS`
(10 s). A restarted manager resumes its executions; a replacement pod with a new name takes over
after `DRIVER_LEASE_SECONDS` (60 s). See [Executions](../operations/executions.md).

## External PostgreSQL

```bash
# .env
DEPLOY_POSTGRES=false
DATABASE_URL=postgresql://reflowfy:...@pg.prod:5432/reflowfy
```

`reflowfy deploy` splits the URL into `postgresql.external.*`. Behind PgBouncer, set
`DB_SESSION_KEEPALIVES=false` on the services (PgBouncer rejects the startup options Reflowfy
uses for TCP keepalives).

Finished executions, their jobs and finished DLQ entries are deleted after
`EXECUTION_RETENTION_HOURS` (24) by default; set it to `0` on the manager to keep them. An execution
with a failed job is kept `FAILED_EXECUTION_RETENTION_HOURS` (168), and archived DLQ entries
`DLQ_ARCHIVE_RETENTION_HOURS` (720).

## Monitoring

```bash
# Pods of the release
reflowfy check

# Executions (manager, through its Route, its Ingress host or a port-forward)
kubectl port-forward svc/reflowfy-reflow-manager 8001:8001
curl localhost:8001/executions/<execution_id>/stats
curl localhost:8001/stats/overview

# Prometheus metrics: API and manager on /metrics of their port, workers on :9100/metrics
```

See [Observability](../operations/observability.md) for logs, metrics and job stats, and
[Executions](../operations/executions.md) for pause, resume, cancel and retry.
