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
| **Overview** | A [timeline](#move-through-time) of every run, past and scheduled, with the jobs they finished, what failed, and each pipeline's success |
| **Executions** | Every run, newest first, by state and pipeline. A run's page has its progress, jobs, errors and settings, and the buttons to pause, resume, cancel and retry |
| **Pipelines** | Each pipeline with its parameters, steps, source, destination and recent runs. **Run** opens a [form made from its parameters](#run-a-pipeline) |
| **Errors** | Failed jobs of all pipelines, grouped by the kind of error |
| **Schedules** | Cron schedules, their next runs, pause and resume |
| **DLQ** | [Runs queued for a later time](#queue-a-run-for-later), and the archive of those that could not start |
| **System** | Health of each service, workers, PostgreSQL connections, Kafka lag |
| **Settings** | The connection to this deployment, and the console's [theme](#use-dark-mode) and [main color](#change-the-main-color) |

The pages update by themselves. **Ctrl K** or `/` searches for a pipeline, a page or a run by its ID.

**New to it?** Select **Guide** in the sidebar. It walks you through the real pages: finding your way
around, finding out why a run failed, running a pipeline, and pausing or cancelling one.

## Move through time

Everything on the Overview is about the time range at its top: the timeline, the jobs finished, each
pipeline's failures and success, and the errors under them.

| To | Do this |
|---|---|
| Pick a range | Select the range at the top, then a quick range such as **Last 24 hours**, or exact times |
| Zoom in | Drag across the timeline, or select **+** |
| Zoom at the pointer | Hold **Ctrl** (**⌘** on a Mac) and scroll |
| Move back or forward | Hold **Shift** and scroll, or select the arrows beside the range |
| Zoom out | Double-click the timeline, or select **−** |
| Follow the clock again | Select **Back to live** |

With the timeline selected, the keys `+`, `-`, `←`, `→` and `0` (back to live) do the same.

- Select a bar to see its run at the side, without leaving the page. A bar with a number is several
  short runs: select it to zoom in on them.
- The pale end of a running bar is where the run should finish if it goes on as it does now.
- Point at an error to see which pipelines it hit.

A run's jobs are drawn evenly over the time the run took, so in a range that cuts through a run the
number of jobs is an estimate.

The timeline goes back 24 hours. With the [run history](./history.md) turned on, it goes as far back
as the history is kept, up to 30 days unless you changed it.

## Run a pipeline

The form of a [push pipeline](../core-concepts/pipelines/push-pipeline.md) also has a box for its
records: a JSON list of objects, or of strings such as `["29282", "34455"]`. Under the box it says
what will be sent, for example "Pushes 2 strings."

Besides the pipeline's parameters, the form takes three optional settings for this run:

- **Rate limit**, in jobs per minute, and **record rate limit**, in records per minute. Left empty,
  the pipeline's own [limits](./executions.md#rate-limits) apply; `0` means no limit.
- **Reason**: [why you start the run](./executions.md#the-reason-for-a-run). It shows on the run's
  page, but not for a run read from the [run history](./history.md), which does not keep it.

## Queue a run for later

The [DLQ](./scheduling.md#the-dlq-run-this-later) holds runs to start at a later time. An entry has
its own parameters, limits and reason. Besides filling in a new one, you can start from a run or an
entry that exists, and change it before you queue it:

- **Send to DLQ…** on a run's page queues the same pipeline again.
- **Copy from an execution** on the DLQ page fills the form from a run you choose.
- **Queue again…** on an entry of the DLQ page queues it once more.

This queues a new run of the whole pipeline. To run only a run's failed jobs again, use its retry
button.

## Details at the side

Selecting a job, for example, opens its details in a panel at the right, over the page. Drag the
handle on the panel's left edge to make it wider or narrower, and double-click the edge to go back to the usual
width. The button beside **Close** opens it over almost the whole page, and back. From the keyboard,
move to the edge with Tab and use the left and right arrow keys. Your browser remembers the width.

## Use dark mode

The console is light or dark as your device is set. To change it, select the moon or sun button in the
top bar, or open **Settings** and select **Light**, **Dark** or **Same as device** under **Appearance**.
Your browser remembers your choice.

### What a job did

The job panel lists the job's steps in the order they ran, from the fetch to the send. Each has its
records in and out, a time bar and how long it took. Select a step to see why it skipped records,
what it retried and where it sent.

- **A failed job** shows its error at the top, and the step that failed is red and already open.
- **A job that was retried** has a button for each attempt, with that attempt's own error. The steps
  of an earlier attempt come from its trace, so without [telemetry](./observability.md) you see only
  its error and time.
- **View logs** opens the job's lines in Kibana, filtered by its execution and job. The arrow beside
  it opens the whole execution's instead. It needs
  [`KIBANA_URL`](./observability.md#links-from-the-web-console-to-kibana).

Each bar starts where the step really began, with or without telemetry. Jobs that ran on workers of an
older version, and jobs read from the run history without their trace, show the order only, and
the fetch and the duplicate check have no time.

## Change the main color

The console is green. To change it, open **Settings** and use the color picker under **Appearance**:
drag in the color area and on the hue slider, type a color code such as `#7a35b0`, or select one of the
quick colors. It changes at once, for you only: your browser remembers it, and other people keep
their own.

It is the color of buttons, links and the current page. The colors of states stay the same: blue is
running, green completed and red failed. Text uses a darker shade of a light color, and in dark mode a
lighter shade of a dark one, so that you can still read it.

## What needs more setup

| To see | Set up |
|---|---|
| Runs older than PostgreSQL keeps, and trends over 7 or 30 days | [Run history in ClickHouse](./history.md) |
| When each step of a job began, and the CPU and memory of each process | [Telemetry](./observability.md) |
| **View logs in Kibana** on runs and **View logs** on jobs | [`KIBANA_URL`](./observability.md#links-from-the-web-console-to-kibana) |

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
