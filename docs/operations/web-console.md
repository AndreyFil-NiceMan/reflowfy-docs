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

The API sends the console's own files gzipped, about 390 KB instead of 1.3 MB, so it opens fast without a
compressing proxy in front. The JSON answers the console reads are gzipped too, from 4 KB on, for a browser or
client whose `Accept-Encoding` takes it.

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
| **Executions** | Every run, newest first. [Filter and sort](#find-a-run) by the columns. [Select one](#look-at-a-run) to see everything about it at the side, and to pause, resume, cancel or retry it |
| **Pipelines** | Every pipeline by folder, with its last run and next run. [Select one](#look-at-a-pipeline) to see its runs, steps, schedules and parameters at the side. **Run** opens a [form made from its parameters](#run-a-pipeline) |
| **Errors** | Failed jobs of all pipelines, grouped by the kind of error. Select **All runs with failed jobs** to list the runs of those pipelines with failed jobs, whatever the error or time |
| **Schedules** | Cron schedules, the next to run first. Select one for its next times, parameters and recent runs, and to [pause or resume](./scheduling.md#pausing-and-resuming) it, or [tick several](#pause-several-schedules) |
| **DLQ** | [Runs queued for a later time](#queue-a-run-for-later), and the archive of those that could not start |
| **System** | Health of each service, workers, PostgreSQL connections, Kafka lag |
| **Settings** | The connection to this deployment, and the console's [theme](#use-dark-mode) and [main color](#change-the-main-color) |

The pages update by themselves. When a page cannot be read, it says so and shows no totals. A pipeline
file that does not load is listed on **Pipelines** with its error. **Ctrl K** or `/` searches for a pipeline, a page or a run by its ID.

**New to it?** Select **Guide** in the sidebar. It walks you through the real pages: finding your way
around, finding out why a run failed, running a pipeline, and pausing or cancelling one.

## Look at a pipeline

**Pipelines** lists every pipeline in its folder. The folders start closed. Select one to open it, or
open them all with the button at the end of the filters; the browser remembers which ones you
opened. A closed folder sums up its pipelines: how many are failing or running, how many of their
runs succeeded, and which one runs next. Show only those that are failing, running, never run or have a paused schedule with the
buttons above the list. **Failing** means that the last run failed, or that jobs of it have failed so far.

**From and to** shows the icons of the source and the destination. Point at one to see its name.

Select a pipeline to open it at the side. The list stays as you left it.

| Tab | What it shows |
|---|---|
| **Overview** | The source, steps and destination, why the last run failed, and the newest runs |
| **Runs** | The newest 50 runs, and how long each took |
| **Performance** | The slowest steps, [why records were skipped](../core-concepts/skipping.md), jobs per day and top errors. It needs the [run history](./history.md) |
| **Schedules** | Each schedule and its next run, with **Pause** and **Resume** |
| **Configuration** | The parameters and settings, and the command that tests the pipeline |

The address in the browser names the open pipeline or run, so you can send it to someone.

A pipeline that says **No run route** cannot be started from the console. The Pipelines page lists
the problem: one of its parameters has a [reserved name](../core-concepts/pipelines/pipeline-parameters.md)
or a name that Python does not allow for an argument, such as `from`, or its parameters could not be read
when the API started. Solve that, then restart the API.

While a pipeline's `define_parameters` raises, for example because it reads its choices from a database
that is down, its run form keeps what you typed but cannot start a run.

## Find a run

On **Executions**, select the name of a column to filter by it, and the arrow beside the name to sort by
it. Select the arrow again to turn the order around.

| Column | Filter | Sort |
|---|---|---|
| **Started** | A time range | Newest or oldest first |
| **Pipeline** | One pipeline or several. Search by name or folder; **Select all** picks what the search found, up to 100 at once | By name |
| **Started by** | By hand or through the API, a schedule, the DLQ, a job, a hook | |
| **Execution** | An ID, or how it begins | |
| **Jobs** | **Only runs with jobs** hides the runs that completed without any job | Most or fewest first |
| **Records out** | | Most or fewest first |
| **Took** | | Longest or shortest first, counted from when the run started |
| **State** | One state or several. A run that ended with failed jobs is **Failed** | |

- Filters and order apply to every run, not only to the page you see. The number beside a choice says how
  many runs it has with the other filters as they are.
- The filters in use are listed above the table, with the number of runs that pass them all. Select **×**
  to remove one, or **Clear all**.
- The address in the browser holds the filters and the order, so you can bookmark a list or send it to
  someone.
- A run that a schedule started names the schedule under **Started by**.
- How far back the list goes depends on what is kept: about a day, or as long as the
  [run history](./history.md) if it is turned on.

## Look at a run

A run opens at the side of the page you are on, wherever you select it: in the list, on a pipeline, on
an error or on a schedule. Close it to go on where you were.

| Tab | What it shows |
|---|---|
| **Overview** | Why it failed, its jobs by state, the records it read and sent, what each retry ran and how it went, and what started it. Select a state or an error to list its jobs |
| **Jobs** | Every job. [Filter and sort](#find-a-job) by the columns. Select one for [its steps and logs](#what-a-job-did) |
| **Errors** | The failed jobs by kind of error, each with its own retry button and a list of its jobs, and the [failed records](./failed-records.md) that were set aside |
| **Child runs** | The run that started this one, and the runs it started. One that Postgres has deleted says so, or shows how it ended if the [run history](./history.md) is on |
| **Timeline** | When it was created and planned, each end and each retry, and the result of its [end hook](./chaining.md#lifecycle-hooks) |
| **Configuration** | Its parameters, mode and rate limits |

The buttons are at the top: **Pause**, **Resume** and **Cancel** while it runs, **Retry failed jobs** or
**Run again** after it. **More** has the others. A run read from the [run history](./history.md) has
only its overview and jobs, and cannot be changed.

If a run completed but some of its records failed, it is marked **N records failed** in the list, and
**Retry failed records** runs only those again. The list then says, for each record, whether the job that runs it again has ended, and how.

If the failures of a run are not in the run history yet, **Retry failed jobs** says so. Try again in a
moment, or select **Requeue without history**: the jobs run again, and their failures are left out of
the history for good.

While a run is running, **Running for** also says when it should end if it goes on as it does now, such as
**done at about 17:40**. If that is not today it says the day, such as **Tomorrow 06:00**, and when it is
more than 24 hours away also in how many days: **31 Dec 14:20, in 3 d**. It shows once the run is planned
and its first jobs have finished.

### Change the rate limits of a run

While a run is running or paused, select **Change limits** on its **Overview** or **Configuration** tab.
Set the job rate, the record rate or both; an empty field or `0` means no limit. The change holds within
about a second, also for the jobs that already wait. A paused run sends nothing new until it is resumed. Only
this run changes: the pipeline keeps its own limits for the next one.

An `api_destination` that sends each job as one request cannot keep to a record limit, and its jobs
would fail: limit the jobs instead. [Changing a rate mid-run](./executions.md#changing-a-rate-mid-run)
says what happens to the jobs already on their way, and how to do the same with the API.

### Find a job

The columns of the **Jobs** tab work like those of the Executions page: select a name to filter, an
arrow to sort.

| Column | Filter | Sort |
|---|---|---|
| **Job** | A job ID or how it begins, or a batch number | Oldest or newest first |
| **State** | One state or several | |
| **Records** | | Most or fewest records read first |
| **Took** | | Slowest or fastest first |
| **Error** | One kind of error or several | |

Filters and order apply to every job of the run, not only to the page you see. Jobs that have not run
come last when you sort by **Records** or **Took**, whichever way, and so do jobs that read no records when you
sort by **Records**. The jobs of a run read from the
[run history](./history.md) are filtered by outcome only.

## Move through time

Everything on the Overview is about the time range at its top right: the jobs finished,
the timeline with each pipeline's failures and success, and the errors.

| To | Do this |
|---|---|
| Pick a range | Select the range at the top, then a quick range such as **Last 24 hours**, or days on the calendar. Type the times under it for part of a day |
| Zoom in | Drag across the timeline, or select **+** |
| Zoom at the pointer | Hold **Ctrl** (**⌘** on a Mac) and scroll |
| Move back or forward | Hold **Shift** and scroll, or select the arrows beside the range |
| Zoom out | Double-click the timeline, or select **−** |
| Follow the clock again | Select **Back to live** |

With the timeline selected, the keys `+`, `-`, `←`, `→` and `0` (back to live) do the same.

- Pipelines are listed under the folder their file is in. Select a folder to close it: one line then
  shows when its pipelines ran, with their failed jobs and **Job success**, the share of their jobs (not of their runs) that
  succeeded. The button beside the filter
  closes or opens every folder. Your browser remembers the closed ones.
- **Jobs finished** always counts every pipeline, whatever the timeline is filtered to.
- Select a bar to see its run at the side, without leaving the page. A bar with a number is several
  short runs: select it to zoom in on them. Runs too close together for the closest zoom are listed on
  the Executions page instead.
- A run is **Partly failed** when all its jobs ended and only some of them failed. Its bar is green with a
  red end as long as the share that failed. A bar that is all red is a run where no job succeeded, or that
  stopped before all its jobs ran.
  In the lists and in the API the state of such a run is **Failed**.
- An empty outline is a run with **No jobs**: it completed, but the source had nothing to process.
- The pale end of a running bar is where the run should finish if it goes on as it does now.
- Point at an error to see which pipelines it hit.

If ClickHouse does not answer, **Executions** lists only the runs that PostgreSQL still holds, and says
so. The older runs come back by themselves once it answers.

A run that you retried after it ended has a bar for each time it ran, with nothing between them, and
**Took** counts only those times. Point at a bar to see what that retry did: the jobs it ran, how many
completed and how many failed again. The run's **Overview** lists the first run and every retry under
**Retries**. What you retry while a retry still runs counts as part of that one. Each bar has the color
of how the run stood when that part ended; the counts above the timeline are of the runs as they are now.

A run you retried before you upgraded to a version that keeps this is one long bar. So is a run copied
to the [run history](./history.md) before version 3 of its tables, once PostgreSQL has deleted it
([24 hours after its end, or 168 with a failed job](./executions.md#listing-runs)). With more than 200
retried runs in the range, sorting **Executions** by **Took** can misplace runs copied before version 3
([Runs that are not copied yet](./history-api.md#runs-that-are-not-copied-yet)).

The numbers are the server's own count. In a range that reaches back a day or more, the bars of finished
jobs are an hour wide or more. If ClickHouse does not answer, the Overview shows what PostgreSQL still
holds of a range of up to the last 24 hours, and says so. Longer ranges cannot be read until it answers.
Where `EXECUTION_RETENTION_HOURS` is less than 24, read that number of hours for the day and the 24 hours here.

The timeline goes back 24 hours. With the [run history](./history.md) turned on, it goes as far back
as the history is kept, up to 30 days unless you changed it.

## Run a pipeline

Select **Run** beside a pipeline. A panel opens at the side, with up to three steps:

1. **Parameters**: what the pipeline runs with.
2. **When and how**: now or later, the mode and the limits. A run for later waits in the
   [DLQ](./scheduling.md#the-dlq-run-this-later).
3. **Check and start**: what will run, and your reason. **Show request** gives the same run as a
   `curl` command.

A pipeline without parameters opens at the last step. After you start a run you stay where you were,
and a message links to the run. The message stays until you close it or open the run.

The first step of a [push pipeline](../core-concepts/pipelines/push-pipeline.md) also has a box for its
records: a JSON list of objects, or of strings such as `["29282", "34455"]`. Under the box it says
what will be sent, for example "Pushes 2 strings." If the records are in Elasticsearch, you can
[search for them](#find-records-in-elasticsearch) instead.

Besides the pipeline's parameters, a run takes three optional settings:

- **Rate limit**, in jobs per minute, and **record rate limit**, in records per minute. Left empty,
  the pipeline's own [limits](./executions.md#rate-limits) apply; `0` means no limit. **The pipeline
  decides** means that its code works out the limit for each run.
- **Reason**: [why you start the run](./executions.md#the-reason-for-a-run). It shows on the run's
  overview, but not for a run read from the [run history](./history.md), which does not keep it.

Four things about the parameters:

- A list is a JSON list, or its items with commas or new lines between them, so you can paste a column
  of a sheet. Under the field you see how many items it holds. Numbers are sent as numbers: write
  `"1", "2"` to send them as text.
- An optional yes/no parameter with no default stays **Not set** until you choose.
- A [day](../core-concepts/pipelines/pipeline-parameters.md#dates-and-times) is typed as `2026-12-27`,
  or picked with the calendar button in its field. **Today** and **Yesterday** are the days where you are.
- A date and time is typed as `2026-12-27 17:30:00`, or picked: the day in the calendar, a half hour
  in the list, or the exact time in the field under them. It is on your own clock. Under the field
  you see what is sent, in UTC: `Sent as 2026-12-27T15:30:00Z`.
  A pipeline with [its own time zone](../core-concepts/pipelines/pipeline-parameters.md#in-your-own-time-zone)
  has a second line, with the text it works with: `The pipeline gets 2026-12-27 17:30:00 (Asia/Jerusalem)`.
  A moment pasted with its zone, as Kibana copies it, is sent as it is.

If you close the panel or go to another page after you typed in it, the console asks before it discards
what you typed. A query written in Archaeologist counts too. Reloading or closing the tab asks as well,
in the browser's own words.

If the API does not answer after you start a run, the console cannot know whether it started, and says
so: look at **Executions** before you try again.

## Find records in Elasticsearch

**Archaeologist** fills the records of a push pipeline from an Elasticsearch search. In
the first step of the run, select **Open Archaeologist**. It opens on top, with three steps:

1. **Where to look**: one of your project's Elasticsearch sources, the index (a name, or a pattern
   such as `orders-*`), and the field that holds the ID, such as `order_id` or `customer.id`. `_id`
   is the document's own ID.
2. **Which documents**: the query, in Elasticsearch JSON, such as `{"term": {"status": "failed"}}`.
3. **Check and load**: how many records there are, and a list of the first IDs. **Approve and load**
   puts them in the run.

Loading does not start anything. Go on with the run, then start it within 30 minutes: the search is
not kept longer, so such a run cannot be set for later.

Only the IDs are pushed, as a plain list. Each ID is one record, and a number stays a number:

```json
[2838, 2839, 2840]
```

So `records` in the pipeline's hooks holds the values themselves, not objects. To read the rest of each
document, fetch it by its ID in the pipeline's
[`define_source`](../core-concepts/pipelines/push-pipeline.md).

:::note
Release 1.2.1 pushed an object per ID, such as `{"order_id": 2838}`. A pipeline that reads
`record["order_id"]`, or sets `dedup_key = "order_id"`, must use the record itself instead. See
[what a plain record means for the other hooks](../core-concepts/pipelines/push-pipeline.md).
:::

- An ID that several documents share is loaded once. Documents without the field are left out. The
  panel shows how many of each.
- The run gets exactly the records you approved, even if the index changed since. Start it within 30
  minutes; after that, search again.
- A search can match at most 200,000 documents and take at most 20 seconds. Narrow the query if it
  is more.
- Use `now` in a `range` query only. Anywhere else it means the time of the run, so the run can find
  other records than you approved, and is then refused.
- Loaded records cannot be [queued for later](#queue-a-run-for-later).
- The run's [reason](./executions.md#the-reason-for-a-run) says which search its records came from.

### Which sources you can choose

The list holds the Elasticsearch sources of your project's `sources/` folder. A source is a function
that returns an `elastic_source(...)`, is annotated `-> BaseSource` and needs no arguments:

```python
from reflowfy import BaseSource, elastic_source, secret

def orders_archive() -> BaseSource:
    return elastic_source(
        url="https://es-archive:9200",
        auth=("reader", secret("ES_PASSWORD")),
        index="orders-*",
        base_query={"query": {"match_all": {}}},
    )
```

A search uses the source's address, login and connection settings, but not its index or query.

- A function without the annotation is not called, so not listed. The manager logs
  `archaeologist_source_left_out`.
- A source that a pipeline builds in its own `define_source` is not listed. To search it, move it to a
  function in `sources/` and call that function in the pipeline. Release 1.2.1 listed pipelines too.

The ReflowManager connects to Elasticsearch, so set the credentials there too. Each source is read once:
restart the ReflowManager after you change one.

:::warning Who can search
Anyone who can use the console can search every index these logins can read, and sees the values of
the field they name. Use a login that reads only what they may see, or set
`ARCHAEOLOGIST_ENABLED=false` on the ReflowManager to turn Archaeologist off.
:::

## Queue a run for later

The [DLQ](./scheduling.md#the-dlq-run-this-later) holds runs to start at a later time. An entry has
its own parameters, limits and reason. To queue one, select **Queue a run** on the DLQ page. It opens
**Pipelines**, where you [run the pipeline](#run-a-pipeline) and choose **Later** under **When and
how**.

You can also start from a run or an entry that exists, and change it before you queue it:

- **More**, then **Send to DLQ…**, at the top of a run queues the same pipeline again.
- **Queue again…** on an entry of the DLQ page's **Archive** tab queues it once more.

This queues a new run of the whole pipeline. To run only a run's failed jobs again, use its retry
button.

## Pause several schedules

When a system is down, pause every schedule that needs it at once:

1. On **Schedules**, tick the schedules. The box in the heading ticks all that the filter shows.
2. Select **Pause**, check the list, and type a reason if you want one. All of them get the same.

To start them again, type that reason in the filter, tick the heading's box and select **Resume**. What you ticked
stays ticked when you change the filter. A schedule that could not be paused or resumed stays ticked too, and
a message says why.

## Details at the side

Selecting a pipeline, a run or a job opens its details in a panel at the right, over the page. One opened
from another lies on top of it, a little narrower, and closing it takes you back. Each panel has its
own width, so resizing the one on top leaves the one under it in place. Drag the
handle on the panel's left edge to make it wider or narrower, and double-click the edge to go back to the usual
width. The button beside **Close** opens it over almost the whole page, and back. From the keyboard,
move to the edge with Tab and use the left and right arrow keys. Your browser remembers the width
of the first panel.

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
their own. **Reset to default** brings the green back.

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
