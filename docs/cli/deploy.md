---
sidebar_position: 5
---

# reflowfy deploy

Deploy the API, ReflowManager and workers to OpenShift, Rancher or any other Kubernetes cluster
with the Helm chart that ships inside the package. It runs `helm upgrade --install reflowfy <chart>`
in your namespace, then exposes the API and the manager the way the cluster does it: Routes on
OpenShift, an Ingress elsewhere.

:::warning Build first
`reflowfy deploy` does **not** build images. Run [`reflowfy build`](./build.md) first; deploy
points the deployments at `<registry>/<project>/reflowfy-<service>:<tag>`.
:::

## Usage

```bash
reflowfy deploy [OPTIONS]
```

Options are read from flags, then the environment, then `.env` in the current directory or the
nearest one above it. Every
other setting of the chart goes in `deploy/values.yaml`: the current directory's own, else the one beside
that `.env`, so a deploy from a subfolder uses the project's settings.

## Your own chart settings

Disk size, memory, CPU, KEDA timing and everything else the Helm chart can do is yours to set in
`deploy/values.yaml`, which [`reflowfy init`](./init.md) writes and `reflowfy deploy` reads when it
exists. In the generated file every setting is commented out and shows the chart's default. A
project made before this file existed can create it.

```yaml
# deploy/values.yaml
postgresql:
  primary:
    persistence:
      size: 2Gi
    resources:
      requests: {cpu: 100m, memory: 256Mi}
      limits: {cpu: "1", memory: 1Gi}

worker:
  resources:
    limits: {cpu: "4", memory: 6Gi}
  keda:
    enabled: true
    maxReplicaCount: 20
    pollingInterval: 30
    cooldownPeriod: 300
```

Commit the file. Keep passwords in `.env` or in an existing Kubernetes Secret.

| Option | Description |
|---|---|
| `-f`, `--values FILE` | One more values file, for example per cluster. Repeatable: a later file beats an earlier one, and all of them beat `deploy/values.yaml`. |
| `--set KEY=VALUE` | One setting, written as for Helm. Repeatable. A number or `true` that must be a text, such as the value of a variable or a node label, goes in a file instead, in quotes. |
| `--dry-run` | Show every setting and where it comes from, then the manifests Helm would install. Changes nothing. Passwords and Secrets are shown as `***`. |

When the same setting is in several places, the strongest one is used. From weakest to strongest:

1. the chart's default
2. `.env` or the environment
3. `deploy/values.yaml`, then the `--values` files
4. an option typed on the command line, such as `--workers 5`
5. `--set`

A setting of `.env` that loses to a file is reported:

```text
ℹ️  worker.replicaCount = 3 from deploy/values.yaml; .env (WORKERS) is not used
```

The settings are listed under [Chart values](../deployment/kubernetes.md#chart-values). The chart
refuses one it does not know, so a misspelled name stops the deploy instead of doing nothing:

```text
Error: values don't meet the specifications of the schema(s) in the following chart(s):
reflowfy:
- worker: Additional property replicaCout is not allowed
```

## Prerequisites

1. `helm` (Helm 3) on `PATH` and `kubectl` or `oc` logged in to the cluster: Helm deploys to the
   cluster your current context points at. A missing `helm` gives a one-line error.
2. The images built and pushed (`reflowfy build`), and the cluster able to pull them
   (`--image-pull-secret` for a private registry).
3. An existing Kafka cluster, with the job topic created (default `reflow.jobs`).
4. KEDA installed in the cluster, if you use `--keda`.
5. The namespace. The command does not create it: `kubectl create namespace <ns>` (or
   `oc new-project <ns>`).

## Options

### Platform

| Option | Env var | Default | Description |
|---|---|---|---|
| `--platform` | `DEPLOY_PLATFORM` | `openshift` | `openshift`: creates the Routes `reflowfy-api` and `reflowfy-manager` with `oc`. `kubernetes`: Rancher (RKE2, K3s) or any other cluster; needs no `oc`. |
| `--api-host` | `INGRESS_API_HOST` | | `kubernetes` only. DNS name the Ingress serves the API on. |
| `--manager-host` | `INGRESS_MANAGER_HOST` | | `kubernetes` only. DNS name the Ingress serves the manager on. |
| `--ingress-class` | `INGRESS_CLASS` | the cluster's default | `kubernetes` only. For example `nginx` or `traefik`. |
| `--ingress-tls-secret` | `INGRESS_TLS_SECRET` | | `kubernetes` only. An existing TLS secret in the namespace that covers the hosts. |

A service without a host is not exposed. With neither host there is no Ingress, and the command
prints the `kubectl port-forward` lines that reach the services. The Ingress options are refused
on OpenShift. See
[Rancher and other Kubernetes clusters](../deployment/kubernetes.md#rancher-and-other-kubernetes-clusters).

### Images

| Option | Env var | Default | Description |
|---|---|---|---|
| `--registry` | `REGISTRY` | _(required)_ | Registry the images were pushed to. |
| `--project` | `PROJECT` | the namespace | Path segment in the image names. Note that `reflowfy build` defaults it to `reflowfy`: set `PROJECT` in `.env` so both commands agree. |
| `-t`, `--tag` | `IMAGE_TAG` | installed Reflowfy version | Image tag to deploy. |
| `--image-pull-secret` | `IMAGE_PULL_SECRET` | | `imagePullSecret` for a private registry. |
| `--namespace` | `NAMESPACE` | `reflowfy` | Target namespace. |
| `--busybox-image` | `BUSYBOX_IMAGE` | `busybox:1.36` | Init-container image that waits for PostgreSQL and Kafka. |

Images are deployed with `pullPolicy: Always` and a fresh timestamp on every run, so pods roll
even when the tag did not change.

### Kafka

| Option | Env var | Default | Description |
|---|---|---|---|
| `--kafka` | `KAFKA_BOOTSTRAP_SERVERS` | _(required)_ | Broker address(es), comma-separated. |
| `--kafka-topic` | `KAFKA_TOPIC` | `reflow.jobs` | Job topic. |
| `--kafka-group-id` | `KAFKA_GROUP_ID` | `reflowfy-workers` | Workers' consumer group. |
| `--kafka-sasl` / `--no-kafka-sasl` | `KAFKA_SASL_ENABLED` | `--kafka-sasl` | SASL authentication. |
| `--kafka-username` | `KAFKA_SASL_USERNAME` | | SASL username. |
| `--kafka-password` | `KAFKA_SASL_PASSWORD` | | SASL password, stored in a chart-managed secret. Required with SASL unless `--kafka-existing-secret`. |
| `--kafka-existing-secret` | `KAFKA_SASL_EXISTING_SECRET` | | A secret with `username` and `password` keys, used instead. |

### Database

| Option | Env var | Default | Description |
|---|---|---|---|
| `--deploy-postgres` / `--no-deploy-postgres` | `DEPLOY_POSTGRES` | `--deploy-postgres` | Deploy PostgreSQL (Bitnami subchart). `--no-deploy-postgres` uses `DATABASE_URL` from the environment / `.env` (required then). |
| `--postgres-image` | `POSTGRES_IMAGE` | chart default | Custom PostgreSQL image (e.g. from an internal mirror), also pinned by digest: `registry:5000/postgres:15@sha256:…`. The digest is not sent when `deploy/values.yaml` or `--set` names another tag or repository. |
| `--postgres-password` | `POSTGRES_PASSWORD` | | Password for the `reflowfy` user and the superuser. Applied when the database is first created. |
| `--pg-route` / `--no-pg-route` | `POSTGRES_ROUTE_ENABLED` | `--no-pg-route` | `openshift` only. Passthrough Route (TLS) so desktop pgAdmin/psql can connect. Requires `--postgres-password`. Publishes the database on the apps domain: turn it off afterwards. |

The database's disk is 10 GB on a new release; set `postgresql.primary.persistence.size` in
`deploy/values.yaml` for another size. Kubernetes does not allow a change on an existing database,
so `reflowfy deploy` asks the cluster (with `kubectl` or `oc`) for the size and storage class it
has and keeps them. If your settings ask for others, it stops before anything changes. For a larger
disk it prints the two commands to run once, which work if the storage class allows growing. A disk
cannot shrink. A release made by 1.1.16 or earlier stays at 1 GB. If the deploy cannot ask, it
prints a warning and goes on. 1.1.17, 1.1.18 and 1.2.0 did not do this: upgrading an older release with
them fails with `updates to statefulset spec ... are forbidden`. Deploy again with a later version.

### Workers and KEDA

| Option | Env var | Default | Description |
|---|---|---|---|
| `--workers` | `WORKERS` | `1` | Worker replicas without KEDA. |
| `--keda` / `--no-keda` | `KEDA_ENABLED` | `--no-keda` | Autoscale workers on consumer-group lag. |
| `--keda-min` | `KEDA_MIN_REPLICAS` | `0` | Minimum workers. |
| `--keda-max` | `KEDA_MAX_REPLICAS` | `100` | Maximum workers. |
| `--keda-lag-threshold` | `KEDA_LAG_THRESHOLD` | `10` | Lag per replica that triggers a scale-up. |

### Logs

| Option | Env var | Description |
|---|---|---|
| `--log-destination` | `LOG_DESTINATION` | `stdout`, `elastic` or `both` (chart default `both`). |
| `--elastic-log-url` | `ELASTIC_LOG_URL` | Elasticsearch for shipped logs. |
| `--elastic-log-username` / `--elastic-log-password` | `ELASTIC_LOG_USERNAME` / `ELASTIC_LOG_PASSWORD` | Its credentials (the password goes into a chart-managed secret). |
| `--kibana-url` | `KIBANA_URL` | Kibana, for the web console's log links. |

### API token

| Option | Env var | Description |
|---|---|---|
| `--api-token` | `REFLOWFY_API_TOKEN` | Bearer token the API and the manager require (kept in a chart-managed secret). |
| `--api-token-secret` | `REFLOWFY_API_TOKEN_SECRET` | A secret holding the token under the key `token`, used instead. |

Without either, the command warns that both services accept every request.

### Your pipelines' variables

| Option | Env var | Description |
|---|---|---|
| `--env-from-secret` | `PIPELINE_ENV_SECRET` | An existing Secret whose keys become environment variables of every service: what your pipelines read with `secret("ENV")`. Make it from `.env.pipelines`, see [Kubernetes](../deployment/kubernetes.md#your-pipelines-environment-variables). |

`extraEnv` and `extraEnvFrom` of `deploy/values.yaml` do the same with one variable at a time, or for
one service. The command names the variables of `.env` and `.env.pipelines` that only your pipelines
read and that none of these brings to the cluster.

### Every other setting

Settings of `.env` without a flag are sent too when they are set: `LOG_LEVEL`, `LOG_JSON`,
`ENVIRONMENT`, `KAFKA_SECURITY_PROTOCOL`, `KAFKA_SASL_MECHANISM`, the other `ELASTIC_LOG_*`,
`OTEL_EXPORTER_OTLP_ENDPOINT`, `OTEL_TRACES_SAMPLER_ARG` and `REFLOWFY_TRACE_*`. A blank one leaves
the chart's default. Settings that concern only your machine (`REFLOWFY_BASE_IMAGE`,
`PGADMIN_IMAGE`, …) stay there.

### Run history and telemetry

No flags: set these in the environment or `.env`. They are the variables
[`reflowfy analytics`](./analytics.md) reads, so the deployed manager uses the tables that
`reflowfy analytics init` made.

| Env var | Default | Description |
|---|---|---|
| `ANALYTICS_ENABLED` | `false` | Copy finished runs to your ClickHouse. |
| `CLICKHOUSE_URL` | _(required when on)_ | Its HTTP interface, e.g. `https://ch.internal:8443`, as the cluster reaches it, without a user or password in it. |
| `CLICKHOUSE_USER` / `CLICKHOUSE_PASSWORD` | `default` / | The manager's user: `INSERT` and `SELECT`. |
| `CLICKHOUSE_QUERY_USER` / `CLICKHOUSE_QUERY_PASSWORD` | | A `SELECT`-only user for `/analytics/*`. |
| `CLICKHOUSE_EXISTING_SECRET` | | A secret with the key `writer-password` (and `reader-password`, `collector-password`), used instead of the passwords. |
| `CLICKHOUSE_CA_SECRET` | | A secret with the key `ca.crt`, for a private CA. `CLICKHOUSE_CA_CERTS` is a file on your machine and does not reach the cluster. |
| `CLICKHOUSE_DATABASE`, `CLICKHOUSE_CLUSTER`, `ANALYTICS_*` | | As in [Run history](../operations/history.md). |
| `TELEMETRY_ENABLED` | `false` | Run the collector: job traces and platform metrics. Needs `ANALYTICS_ENABLED`. |
| `OTLP_TOKEN` or `OTLP_TOKEN_SECRET` | generated | What the services send the collector, or a secret with the key `token`. |
| `CLICKHOUSE_COLLECTOR_USER` / `CLICKHOUSE_COLLECTOR_PASSWORD` | the manager's user | The collector's own ClickHouse user. |
| `OTEL_COLLECTOR_IMAGE` | chart default | Collector image, e.g. from an internal mirror. |
| `OTEL_TRACES_SAMPLER_ARG`, `REFLOWFY_TRACE_*` | chart defaults | Which jobs' traces are kept. |

:::warning Every deploy sets everything again
Helm starts from the chart's defaults on each deploy, so a value you set by hand with
`helm upgrade` is reset by the next `reflowfy deploy`. Keep these settings in `.env` or
`deploy/values.yaml` (`analytics`, `clickhouse`, `telemetry`). The command
says before it runs whether run history is on or off.
:::

History can also be turned on in `deploy/values.yaml` (`analytics: {enabled: true}`). The variables
above that `.env` sets still count then, so the passwords stay there; what the file sets wins, and
what neither sets is the chart's default (the user `reflowfy_writer`, for one).

Settings that cannot work (no `CLICKHOUSE_URL`, a number that is not one, telemetry without
history) stop the command before helm runs.

## Example

```bash
# .env
REGISTRY=registry.lab.local
PROJECT=data-team
NAMESPACE=data-team
KAFKA_BOOTSTRAP_SERVERS=kafka-1.prod:9092,kafka-2.prod:9092
KAFKA_SASL_PASSWORD=...
KEDA_ENABLED=true
KEDA_MAX_REPLICAS=20
```

```bash
reflowfy build
reflowfy deploy
reflowfy check
```

On a Rancher cluster, add to `.env`:

```bash
DEPLOY_PLATFORM=kubernetes
INGRESS_API_HOST=reflowfy.apps.example.com
INGRESS_MANAGER_HOST=reflowfy-manager.apps.example.com
```

After the deploy, the command prints how to check the pods, the Routes or Ingress and (with KEDA)
the `ScaledObject`. On OpenShift:

```bash
oc get pods -n data-team
oc get routes -n data-team
oc get scaledobject -n data-team
```

See [Kubernetes / KEDA](../deployment/kubernetes.md) for the chart, its values and operations.
