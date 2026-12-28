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

Init containers (`busybox`) make the manager and the workers wait for PostgreSQL and Kafka, and the API for the manager. All
services discover your pipelines from `PIPELINE_MODULE` (default `pipelines`) at startup.

## Chart values

Set any of these in your project's `deploy/values.yaml`, or with `--values` and `--set`.
[`reflowfy deploy`](../cli/deploy.md#your-own-chart-settings) says which place wins, and
`reflowfy deploy --dry-run` shows the result without changing anything.

| Value | Default | Description |
|---|---|---|
| `extraEnv` / `extraEnvFrom` | `[]` | Environment variables of all three services, [below](#your-pipelines-environment-variables). |
| `kafka.external.bootstrapServers` | `kafka:9092` | Brokers (`--kafka`). |
| `kafka.topic` / `kafka.groupId` | `reflow.jobs` / `reflowfy-workers` | Job topic and workers' group. |
| `kafka.sasl.enabled` | `true` | SASL; `mechanism` `SCRAM-SHA-256`, `securityProtocol` `SASL_PLAINTEXT`. For TLS without a login: `enabled: false` and `securityProtocol: SSL`. |
| `kafka.sasl.username` / `password` / `existingSecret` | `reflowfy` / | Credentials, or a secret with `username` and `password` keys. |
| `postgresql.enabled` | `true` | Deploy PostgreSQL; `false` uses `postgresql.external.*` (host, port, database, username, password or `existingSecret`, and `options`: what follows the `?` in the connection URL). |
| `postgresql.primary.persistence.size` / `storageClass` | `10Gi` / the cluster's default | The database's disk. Fixed once the database exists; [`reflowfy deploy` keeps it](../cli/deploy.md#database). |
| `postgresql.primary.resources` | 500m/2Gi to 2 CPU/4Gi | The database's requests and limits. |
| `postgresql.auth.*` | `reflowfy` | Chart PostgreSQL credentials (`--postgres-password` sets both passwords). |
| `postgresql.auth.existingSecret` | _(empty)_ | A secret you made, used instead, with the keys `password` and `postgres-password`. A database that exists keeps the password it was created with. |
| `postgresql.route.enabled` | `false` | OpenShift passthrough Route (needs TLS and a non-default password). |
| `api.replicaCount` / `reflowManager.replicaCount` | `1` | Replicas. |
| `worker.replicaCount` | `1` | Workers without KEDA (`--workers`). |
| `worker.terminationGracePeriodSeconds` | `120` | Time a stopping worker has to finish its current job. |
| `worker.jobTimeoutSeconds` | `0` | `JOB_TIMEOUT_SECONDS`: fail a job that runs longer; `0` is no limit. See [Job time limit](../operations/executions.md#job-time-limit). |
| `worker.keda.enabled` | `false` | KEDA autoscaling (`--keda`). |
| `worker.keda.minReplicaCount` / `maxReplicaCount` | `0` / `100` | Scale bounds. |
| `worker.keda.lagThreshold` | `10` | Lag per replica. |
| `worker.keda.pollingInterval` / `cooldownPeriod` | `10` / `60` | Seconds. |
| `worker.keda.*` | | More settings, under [KEDA autoscaling](#keda-autoscaling). |
| `*.resources` | api/manager 250m/256Mi to 1 CPU/1Gi; worker 250m/256Mi to 2 CPU/2Gi | Requests and limits. |
| `*.extraEnv` / `*.extraEnvFrom` | `[]` | Variables of one service. |
| `*.nodeSelector` / `tolerations` / `affinity` | | [Which nodes](#where-the-pods-run) the service's pods run on. |
| `*.podAnnotations` / `*.podLabels` | `{}` | Added to the service's pods. |
| `*.serviceAccountName` | _(empty)_ | An existing service account; empty uses the namespace's default. |
| `*.automountServiceAccountToken` | `false` | Give the pods of a service (`api`, `reflowManager`, `worker`) a Kubernetes API token, for a pipeline or sidecar that calls the cluster. |
| `*.extraVolumes` / `*.extraVolumeMounts` | `[]` | Volumes for the service's pods, and where its container mounts them. |
| `api.service` / `reflowManager.service` | `ClusterIP`, 8000 / 8001 | `type`, `port`, and `nodePort` for the type `NodePort`. |
| `hostAliases` | `[]` | Extra `/etc/hosts` lines of every pod: `[{ip: 10.0.0.5, hostnames: [kafka-1.lab]}]`. |
| `reflowManager.pipelineModule` | `pipelines` | `PIPELINE_MODULE`. |
| `observability.environment` | `production` | Log tag `service.environment`. |
| `observability.logLevel` | _(empty)_ | `LOG_LEVEL` of every service; empty is `INFO`. |
| `reflowManager.logLevel` | _(empty)_ | Another level for the manager only. |
| `observability.logJson` | `true` | `LOG_JSON`: JSON log lines, or text. |
| `observability.logDestination` | `both` | `stdout`, `elastic` or `both`. |
| `observability.elasticLog.*` | | `url`, `index`, `username`, `password` or `existingSecret`, `verifyCerts`, `caCerts`. |
| `observability.otel.endpoint` | _(empty)_ | OTLP endpoint for traces; empty disables. |
| `observability.kibanaUrl` | _(empty)_ | Kibana, for the web console's log links (`--kibana-url`). |
| `analytics.*` / `clickhouse.*` | off | [Run history](#run-history-in-clickhouse). |
| `telemetry.*` | off | The collector for job traces and platform metrics; `telemetry.collector` takes `image`, `resources`, `nodeSelector`, `tolerations` and `affinity`. |
| `ingress.apiHost` / `ingress.managerHost` | _(empty)_ | Hosts the Ingress serves (`--api-host`, `--manager-host`). |
| `ingress.className` / `ingress.tlsSecret` / `ingress.annotations` | / / ingress-nginx body limit off | Ingress class, TLS secret and annotations. |
| `auth.apiToken` / `auth.existingSecret` / `auth.existingSecretKey` | / / `token` | API authentication, below. |
| `global.imagePullSecrets` | `[]` | Pull secrets (`--image-pull-secret`). |
| `podSecurityContext` / `securityContext` | `{}` | Pod and container security contexts. The images run as UID `10001`, GID `0`. On plain Kubernetes, set `runAsUser: 10001` beside `runAsNonRoot: true`: the init container (`busybox`) runs as root otherwise, and the pod does not start. On OpenShift leave `runAsUser` out: the cluster picks the UID. |
| `busybox.image` | `busybox:1.36` | Init-container image. |

`*` stands for `api`, `reflowManager` and `worker`.

## Run history in ClickHouse

Off by default. Point the manager at your ClickHouse (the chart never deploys one), after
making its tables with [`reflowfy analytics init`](../cli/analytics.md). With `reflowfy deploy`,
set `ANALYTICS_ENABLED`, `CLICKHOUSE_URL` and the rest in `.env`
([the list](../cli/deploy.md#run-history-and-telemetry)): each deploy sends them, and resets
values set by hand. In `deploy/values.yaml`, or with helm itself, the values are:

```yaml
clickhouse:
  endpoint: https://ch.internal:8443   # the HTTP interface
  database: reflowfy
  users:
    writer: reflowfy_writer            # INSERT and SELECT on the database
    reader: ''                         # SELECT only, for /analytics/*; empty = the writer reads
  existingSecret: clickhouse           # a Secret with key writer-password; or writerPassword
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

To name the variables one by one, or to give one to a single service, write them in
`deploy/values.yaml` as in a Kubernetes container. `--env-from-secret` typed on the command line is
added to the file's `extraEnvFrom`; `PIPELINE_ENV_SECRET` gives way to it.

```yaml
extraEnv:
  - name: ORDERS_DB
    valueFrom: {secretKeyRef: {name: orders, key: url}}
  - name: ORDERS_REGION
    value: eu

# Or every key of a secret at once
extraEnvFrom:
  - secretRef: {name: pipelines}
```

`worker.extraEnv`, `reflowManager.extraEnv` and `api.extraEnv` add a variable to one service.
The stronger one wins: the service's own `extraEnv`, then the top-level `extraEnv`, then what the
chart sets, then `extraEnvFrom`. So `extraEnv` is also the way to set a
[Reflowfy variable](../getting-started/configuration.md) that has no chart value:

```yaml
reflowManager:
  extraEnv:
    - {name: MAX_IN_FLIGHT_JOBS, value: "200"}
```

Write numbers and `true`/`false` in quotes: Kubernetes takes only text.

:::warning Variables you added with `kubectl set env`
Helm does not remove them, and Kubernetes refuses a variable that ends up with both a value and a
secret. Remove those that are now in `extraEnv` once, before the next deploy, and `LOG_LEVEL` if you set
it on the API or the workers, which now get it from the chart:

```bash
kubectl set env deployment/reflowfy-reflow-manager deployment/reflowfy-worker -n <namespace> \
  ORDERS_DB- LOG_LEVEL-
```
:::

## Where the pods run

```yaml
# deploy/values.yaml
worker:
  nodeSelector: {disk: ssd}
  tolerations:
    - {key: batch, operator: Exists}
  extraVolumes:
    - {name: ca, secret: {secretName: company-ca}}
  extraVolumeMounts:
    - {name: ca, mountPath: /etc/company-ca, readOnly: true}
```

The same settings exist for `api` and `reflowManager`. The bundled PostgreSQL has its own under
`postgresql.primary`, as in the
[Bitnami chart](https://github.com/bitnami/charts/tree/main/bitnami/postgresql).

## KEDA autoscaling

```bash
reflowfy deploy --keda --keda-min 0 --keda-max 20 --keda-lag-threshold 10
```

Or in `deploy/values.yaml`, where the timing can be set too:

```yaml
worker:
  keda:
    enabled: true
    minReplicaCount: 0
    maxReplicaCount: 20
    lagThreshold: 10
    pollingInterval: 10     # seconds between checks
    cooldownPeriod: 60      # seconds without work before going to zero workers
```

KEDA watches the lag of the workers' consumer group on the job topic and scales the worker
Deployment between the bounds: to zero when nothing is queued, up as jobs pile up. Workers
beyond the topic's partition count stay idle, so give the topic at least `--keda-max`
partitions. The manager keeps at most `MAX_IN_FLIGHT_JOBS` (1000) jobs dispatched per
execution, which bounds the lag one execution creates.

```bash
kubectl get scaledobject -n <namespace>
```

The other settings of `worker.keda` are KEDA's own; what is left out keeps KEDA's default:

| Setting | Description |
|---|---|
| `activationLagThreshold` | Lag above which the first worker starts. `0`: any waiting job. |
| `initialCooldownPeriod` | Seconds after the first deploy before the workers may go to zero. |
| `idleReplicaCount` | `0` with a higher `minReplicaCount`: none while idle, at least the minimum once there is work. KEDA takes no other number. |
| `fallback` | Workers to run when KEDA cannot read the lag, such as `{failureThreshold: 3, replicas: 5}`. |
| `behavior` | How fast to scale between 1 and the maximum: the `behavior` of a [HorizontalPodAutoscaler](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/#configurable-scaling-behavior). |
| `annotations` | On the `ScaledObject`; `autoscaling.keda.sh/paused: "true"` stops the scaling. |
| `triggerMetadata` | More settings of KEDA's [Kafka trigger](https://keda.sh/docs/latest/scalers/apache-kafka/), or other values for the chart's own. |
| `extraTriggers` | More triggers beside Kafka's. |

For example, at least three workers during office hours, and a slow scale-down:

```yaml
worker:
  keda:
    enabled: true
    behavior:
      scaleDown: {stabilizationWindowSeconds: 600}
    extraTriggers:
      - type: cron
        metadata:
          timezone: Europe/Berlin
          start: 0 8 * * *
          end: 0 18 * * *
          desiredReplicas: "3"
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

Options after the `?` are kept, in the names of libpq, and apply to the manager and the workers:
`?sslmode=verify-full&sslrootcert=/ca/pg.crt&connect_timeout=10`. The certificate has to be a file
in the pods (see `extraVolumes`). A few that the workers' driver has no match for, such as
`keepalives` and `channel_binding`, apply to the manager only; the worker logs which ones it leaves out.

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
