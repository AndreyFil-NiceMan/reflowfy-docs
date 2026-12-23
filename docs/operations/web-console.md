---
description: "The web console at /ui on the API: how to open it, sign in, what each page shows, and how to turn it off."
---

# Web console

The API serves a web console at **`/ui`**. It shows what is running, what failed and why, and lets you
run, pause, cancel and retry. It is part of the package: there is nothing to install, and no other
service to deploy. It is made for a computer screen, not a phone.

## Open it

| Where Reflowfy runs | Address |
|---|---|
| Docker Compose | `http://localhost:8000/ui` |
| OpenShift | `https://<host of the reflowfy-api Route>/ui` (`oc get route reflowfy-api`) |
| Kubernetes, with an Ingress | `https://<INGRESS_API_HOST>/ui` |
| Kubernetes, without one | `kubectl port-forward svc/reflowfy-api 8000:8000`, then `http://localhost:8000/ui` |

The browser only talks to the API. The ReflowManager does not have to be reachable from outside.

## Sign in

With [`REFLOWFY_API_TOKEN`](../core-concepts/secrets-and-auth.md) set, the console asks for that token
and keeps it until you close the tab.

:::warning Without a token
The console is then open to everyone who can reach the API, and so is starting and cancelling runs. Set
a token before you expose the API.
:::

## Pages

| Page | What it is for |
|---|---|
| **Overview** | Health of each service, a timeline of recent and coming runs, runs in progress, and what needs attention |
| **Executions** | Every run, newest first, by state and pipeline. A run's page has its progress, jobs, errors and settings, and the buttons to pause, resume, cancel and retry |
| **Pipelines** | Each pipeline with its parameters, steps, source, destination and recent runs. **Run pipeline** opens a form made from its parameters |
| **Errors** | Failed jobs of all pipelines, grouped by the kind of error |
| **Schedules** | Cron schedules, their next runs, pause and resume |
| **DLQ** | Runs queued for a later time |
| **System** | Workers, PostgreSQL connections, Kafka lag |
| **Settings** | The connection to this deployment |

The pages update by themselves. **Ctrl K** or `/` searches for a pipeline, a page or a run by its ID.

**New to it?** Select **Guide** in the sidebar. It walks you through the real pages: finding your way
around, finding out why a run failed, running a pipeline, and pausing or cancelling one.

## What needs more setup

| To see | Set up |
|---|---|
| Runs older than PostgreSQL keeps, and trends over 7 or 30 days | [Run history in ClickHouse](./history.md) |
| A job's trace, and the CPU and memory of each process | [Telemetry](./observability.md) |
| **View logs in Kibana** on runs and jobs | [`KIBANA_URL`](./observability.md#links-from-the-web-console-to-kibana) |

## Turn it off

Set `REFLOWFY_UI_DIR=none` on the API (on a cluster, in the Secret that
[`deploy --env-from-secret`](../cli/deploy.md) names). `/ui` then answers 404, and nothing else changes.

## `/ui` answers 404

The API logs why when it starts, as `ui_not_served` with a `reason`:

| `reason` | Meaning |
|---|---|
| `disabled` | `REFLOWFY_UI_DIR` turns it off |
| `no_index` | `REFLOWFY_UI_DIR` names a folder with no `index.html` |
| `not_bundled` | The package was built without the console: a release before 1.2.0 has none, and a wheel you build yourself needs `./scripts/build_ui.sh` first |

With no such line, the API runs an older version. `GET /health` says which one: see
[Upgrading](../deployment/upgrading.md).
