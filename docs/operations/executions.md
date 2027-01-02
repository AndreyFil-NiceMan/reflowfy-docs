---
sidebar_position: 1
---

# Executions and Run Control

Every time a pipeline runs, Reflowfy creates an **execution**: one row in PostgreSQL that owns the run's parameters, rate limit and state. The manager plans the execution into **jobs** (one per slice of the source), dispatches them, and workers report each job's outcome back to the database. PostgreSQL is the source of truth, so a run survives restarts of the manager, the workers and the database itself.

This page covers the states a run goes through, the HTTP endpoints that start and control it, and the settings that keep it alive.

## States

### Execution states

| State | Meaning |
|-------|---------|
| `pending` | Created, not yet planned. |
| `running` | Planning and/or dispatching. |
| `paused` | Nothing new is sent; jobs already in flight finish. |
| `completed` | Every job has finished, and none failed. |
| `failed` | The run ended with one or more failed jobs, broke before it could end, or was force-failed. |
| `cancelled` | Stopped with `/cancel`. |

### A source with no data

When a run gets no records from its source, it ends `completed` with `no_data: true`, so you
can tell it apart from a run that did its work. This happens in two cases:

- **No jobs planned.** Planning finds nothing, as with an Elasticsearch query that matches
  nothing, a SQL query with no rows, an S3 prefix with no matching key, or a `define_jobs`
  that yields no job (a `job([])` plans none either). The manager completes the run right after planning and dispatches nothing: no
  dispatch loop starts. If the run was paused before planning, it stays `paused` and
  completes, still `no_data`, as soon as you `/resume` it.
- **Every job fetched 0 records.** The jobs ran and none got a record: for example a
  custom source that plans its jobs without asking whether they hold data, an
  `id_based_api_source` whose IDs all answer nothing, or a PushPipeline whose
  `define_source` looks up keys that are not there. A job that dropped
  itself with `SkipJob` is your pipeline's decision, not an empty source, so it does not
  count. A run that failed is `failed`, never `no_data`.

The manager logs `execution_no_data` (no jobs) or `execution_no_records` (empty jobs) and
counts the run in `reflowfy_executions_no_data_total{reason="no_jobs"|"no_records"}`. The
flag shows in `/executions/{id}/stats`, in the API's `/executions/{id}/status`, and in the
`ExecutionSummary` that `on_execution_complete` receives (`summary.no_data`).

In the [web console](./web-console.md), a run that planned no jobs shows **No jobs** beside its
state, in the lists and on its page. A run that is still creating its jobs shows **Planning jobs…**,
and one that failed or was cancelled before that was done shows **Planning did not finish**.

`completed`, `failed` and `cancelled` are terminal. Every transition is a compare-and-set in the database, so concurrent requests (a cancel racing the end of a run, a pause racing completion) never overwrite each other: the loser gets a `409`.

### Job states

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> dispatched: sent
    pending --> running: claimed by a worker
    dispatched --> running: claimed by a worker
    running --> completed
    running --> failed
    running --> deduplicated: every record already sent
    running --> pending: job_retry / lease expired
    pending --> cancelled
    dispatched --> cancelled
```

- A job dropped with `SkipJob` is stored `completed` with 0 records (and counted as `skipped` in metrics).
- `deduplicated` appears only with [content deduplication](./deduplication.md).
- `running → pending` happens when [`job_retry`](./retries.md) schedules a retry, or when a worker disappeared and its lease expired.

## Starting a run

### Through the API service

Every registered pipeline gets a typed route on the API service (port `8000` in the scaffolded stack):

```bash
curl -X POST "http://localhost:8000/pipelines/orders_sync/run?region=eu"
```

- **Scalar parameters** (`str`, `int`, `float`, `bool`, and anything with `choices`) are query parameters.
- **List and dict parameters** (for example a `PushPipeline`'s `records`) go in the JSON body.
- `mode` is `local` (the jobs run inside the manager process) or `distributed` (they go to Kafka for the worker pool). Left out, the manager's `EXECUTION_MODE` applies: `local` on the local Docker stack, `distributed` on a cluster.
- `rate_limit` overrides the pipeline's rate, in jobs per minute, and `record_rate_limit` its rate in records per minute.
- `run_reason` says why you started the run ([below](#the-reason-for-a-run)).

A pipeline in a subfolder (`pipelines/team_a/orders.py`) is served at `/pipelines/team_a/orders_sync/run`. `GET /pipelines` lists every pipeline with its parameters, folder and run path.

The API answers `502` when the manager fails, cannot be reached, or when something else answers at its
address (a proxy's page, a redirect).

### Directly on the manager

The manager (port `8001`) has one generic route:

```bash
curl -X POST http://localhost:8001/run \
  -H "Content-Type: application/json" \
  -d '{
        "pipeline_name": "orders_sync",
        "runtime_params": {"region": "eu"},
        "rate_limit": 600,
        "record_rate_limit": 6000,
        "reason": "backfill after the outage"
      }'
```

| Field | Type | Description |
|-------|------|-------------|
| `pipeline_name` | `str` | Required. The pipeline's `name`. |
| `runtime_params` | `dict` | The pipeline's parameters. |
| `rate_limit` | `float` | Jobs per minute; `0` means unlimited. Must be `>= 0`. |
| `record_rate_limit` | `float` | Records per minute, every worker together; `0` means unlimited. Must be `>= 0`. |
| `reason` | `str` | Optional; why you started the run, at most 500 characters. See [below](#the-reason-for-a-run). |
| `mode` | `"local"` \| `"distributed"` | Defaults to the manager's `EXECUTION_MODE`. |
| `execution_id` | `str` | Optional; your own id, without a `/`. A duplicate answers `409`. With the pipeline's name it must fit in about 245 characters; a longer one answers `422`. |
| `enable_duplicate_records` | `bool` | Overrides the pipeline's [deduplication](./deduplication.md) setting for this run. |

The answer is `202 Accepted` with the `execution_id`; planning and dispatch continue in the background. An unknown pipeline answers `404` and invalid parameters `422` right away, rather than failing later. A parameter the pipeline does not declare is ignored and reported in the response's `warnings` (so a typo like `totl=5` does not run silently on defaults).

### The reason for a run

A run can carry a short note on why it was started. It is optional: `run_reason` on a pipeline's run
route, `reason` on the manager's `/run`. The names differ so that a pipeline can still have a
parameter of its own called `reason`.

```bash
curl -X POST "http://localhost:8000/pipelines/orders_sync/run?region=eu&run_reason=backfill%20after%20the%20outage"
```

- At most 500 characters (`422` beyond). Spaces around it are removed, and a blank one is stored as none.
- It shows as `reason` in `GET /executions`, in `/executions/{id}/stats` and in the
  [web console](./web-console.md). A password inside a URL in it is masked.
- It is never written to the logs, and it is not copied to the [run history](./history.md) in
  ClickHouse: it goes when PostgreSQL deletes the run.
- A run queued in the [DLQ](./scheduling.md#the-dlq-run-this-later) starts with the reason of its entry.

## Inspecting a run

| Route | Service | Returns |
|-------|---------|---------|
| `GET /executions` | API, Manager | Runs, newest first. See [Listing runs](#listing-runs). |
| `GET /executions/page` | API, Manager | The same runs in any order, as `{"items": [...], "next_cursor": ...}`. |
| `GET /executions/counts` | API, Manager | How many runs the list has with the same filters: `total`, and for each choice of a filter (`pipelines`, `states`, `triggers`, `jobs`) how many it has with the other filters as they are. |
| `GET /executions/{id}/status` | API | State, total/completed/failed jobs, success rate, error message, `no_data`. |
| `GET /executions/{id}/stats` | Manager | Full statistics (below). |
| `GET /executions/{id}/jobs?state=&error_type=&job=&sort=&order=&limit=&offset=` | API, Manager | Job rows, oldest first. Page with `limit`/`offset` on large runs. `state` takes several, comma-separated; repeat `error_type` for more (empty: failed jobs stored without a type); `job` is how the ID begins, or a batch number. `sort` is `created_at`, `records` (read from the source) or `duration` (of the last try), `order` is `asc` or `desc`; jobs that have not run, or read nothing, come last both ways. |
| `GET /executions/{id}/jobs/page?limit=&cursor=` | API, Manager | The same jobs, filters and orders as `{items, next_cursor}`, up to 1,000 a page (100 by default). Send `next_cursor` as `cursor` with the same filters and order for the next page; it is null on the last one. Use it while a run works: an `offset` can repeat or skip a job when others end and move in the order. |
| `GET /executions/{id}/jobs/counts?state=&error_type=&job=` | API, Manager | How many jobs pass the filters (`total`), and how many each state (`states`) and error type (`error_types`) has with the other filters kept. |
| `GET /executions/{id}/errors?limit=&offset=` | API, Manager | Failed jobs with error messages and tracebacks, oldest first: at most 1000 per request. |
| `GET /executions/{id}/errors/page?limit=&cursor=` | API, Manager | The same rows as `{"items": [...], "next_cursor": ...}`, 100 by default. Pass `next_cursor` as `cursor` for the next page; it is `null` on the last one. |
| `GET /executions/{id}/failed-records?limit=&offset=` | API, Manager | The records that `on_error="keep"` set aside, with their errors. See [Failed records](./failed-records.md). |
| `GET /stats/overview`, `/stats/pipelines`, `/stats/pipelines/{name}`, `/stats/failures` | API, Manager | Aggregates across runs. |
| `GET /stats/timeline?since=&until=&step=` | API, Manager | The jobs that finished in a time range, by outcome, with the records they sent: in total, per `step` seconds (at most a day, and at most 500 steps), per pipeline, and `before`, the range just as long before it. The range ends now at the latest. |
| `GET /stats/errors?since=&until=&parts=` | API, Manager | The failed jobs of a time range by error type. With `parts`, `over_time` says how many failed in each equal part of the range. Filters: `pipeline`, `error_type`. |

`/executions/{id}/stats` includes:

- `state`, `total_jobs`, and job counts: `jobs_pending`, `jobs_dispatched`, `jobs_running`, `jobs_completed`, `jobs_failed`, `jobs_cancelled`, `jobs_retry_scheduled`, `deduplicated_jobs`;
- `created_at`, `started_at`, `completed_at`, and `idle_periods`: the times the run lay ended before a [retry](#controlling-a-run) opened it again, each with `ended_at` and `reopened_at`. `completed_at` is the last end, so leave these out when you work out how long the run took. Each also says how the retry found the run (`state`, `total_jobs`, `jobs_completed`, `jobs_failed`) and what ran again: `jobs_requeued` failed jobs, `records_requeued` [failed records](./failed-records.md) in new jobs, and the `error_type` the retry was limited to, if one (the text of an `error_contains` is not kept). `jobs_running` counts jobs that a cancel left to finish: they ended during the retry. What you retry while a retry still runs is added to that one;
- `records_failed`: [records set aside](./failed-records.md) and not run again yet;
- `checkpoints` (jobs are saved in groups of `CHECKPOINT_BATCH_SIZE`) and `current_checkpoint`;
- `runtime_params` (credentials masked; a push run shows `records` as `{"count": n}`), `rate_limit`, `record_rate_limit`, `rate_limit_changed_at` (set by a [change mid-run](#changing-a-rate-mid-run)), `error_message`;
- `reason`: [why the run was started](#the-reason-for-a-run), `null` when none was given;
- `record_rate`: what the [record rate limit](#what-the-limit-did-to-a-run) did to the jobs so far (`null` without one);
- `no_data`: true when the run completed with nothing from its source ([above](#a-source-with-no-data));
- `parent_execution_id`, `depth` and `child_pipelines` (see [Chaining pipelines](./chaining.md));
- `hooks`: when the [lifecycle hook](./chaining.md#lifecycle-hooks) fired, finished, and its error if any.

Every row the API returns hides credentials: declared secret fields, credential-named keys (`password`, `token`, `Authorization`, ...) and passwords inside URLs.

### Listing runs

`GET /executions/page` returns `{"items": [...], "next_cursor": ...}`, and `GET /executions` the rows
alone, newest first. Both take these filters. A run is listed when it passes all of them.

| Parameter | What it does |
|---|---|
| `pipeline` | Runs of this pipeline. Repeat it for several: `pipeline=orders&pipeline=refunds` |
| `state`, `triggered_by` | One value, or several separated by commas: `state=failed,cancelled` |
| `jobs` | `failed`: runs with one or more failed jobs. `none`: runs that completed without any job. `some`: every run but those, also one still planning or that failed while planning. Several, separated by commas, list a run that is any of them |
| `id` | How the execution ID begins. For a run of a schedule or of the DLQ, the eight characters the web console shows work too |
| `since`, `until` | Created at or after, and before, a time (UTC) |
| `active_since` | Still open, or ended at or after a time |

`limit` is the number of rows: 50 by default, at most 500.

`GET /executions/page` also takes:

| Parameter | What it does |
|---|---|
| `sort` | `created_at` (default), `pipeline`, `jobs`, `records_out` or `duration`. A run lasts from its start, or from its creation while it has not started, and until now while it is open. The time a run lay ended before a retry does not count |
| `order` | `desc` (default) or `asc` |
| `cursor` | The `next_cursor` of the page before, with the same `sort` and `order`. It is `null` on the last page |

While you page, an open run lasts until the time you read the first page. A run whose jobs or records
change meanwhile moves in an order by them: it can be listed again, or not at all in the pages after.

`GET /executions` also takes:

| Parameter | What it does |
|---|---|
| `before` | The ID of the last run of the page before |
| `offset` | How many rows to pass over |
| `latest=true` | Only the newest run of each pipeline |

`GET /executions/counts` takes the filters alone.

### What each route answers

Each of these routes declares its answer in the OpenAPI document (`/openapi.json`, shown at `/docs`). The declaration lists every field a client can rely on, with the values a state field can take. The manager checks every answer against its declaration before sending it. An answer can carry more keys than the declaration names, for example a field added in a newer version, so a client should ignore keys it does not know. A field that a newer version adds is `null` on rows written before that version.

The API service publishes the same declarations for the manager routes it forwards. You can generate a typed client from its document, as the web console does.

Finished executions and their jobs are deleted after `EXECUTION_RETENTION_HOURS` (default `24`; `0` keeps them forever). A run with a failed job or a [failed record](./failed-records.md) waiting is kept longer, `FAILED_EXECUTION_RETENTION_HOURS` (default `168`, never less than `EXECUTION_RETENTION_HOURS`; `0` keeps them forever), so `POST /executions/{id}/retry-failed` still finds its jobs. The child-run requests a purged run made go with it. With [run history](./history.md) on, a run is purged only once it is copied to ClickHouse (or `ANALYTICS_MAX_HOLD_HOURS` later).

## Live updates

`GET /events` on the API is a stream of [server-sent events](https://developer.mozilla.org/docs/Web/API/Server-sent_events)
with the executions as they change. The web console follows it instead of polling.

```bash
curl -N -H "Authorization: Bearer $REFLOWFY_API_TOKEN" \
  "http://localhost:8000/events?execution=<execution_id>"
```

| Event | Data |
|-------|------|
| `executions` | The rows of `GET /executions` that changed. The first one holds every execution followed: the newest 200 and the open ones. Every `executions` event has an `id`. |
| `resumed` | First on a stream opened with `?after=<id>`, the last `id` you received: of the executions, only what changed since follows. A stream that does not begin with `resumed` sends them all, for example after the manager restarted. |
| `execution` | With `?execution=`: that run's `GET /executions/{id}/stats`, each time it changes. |

- The end of a run is always sent on a stream that has named the run. A run that ended while you had
  no stream open is not: when you open one again, an open run its first `executions` event does not name has ended, unless the stream began with `resumed`.
- The manager reads the executions about once a second, once for all open streams, and only while
  there is one. It reads less often when a read takes long.
- A comment (`: keep-alive`) is sent every 10 seconds, so a proxy that closes quiet connections
  after 30 seconds (OpenShift's router by default) keeps the stream open.
- The stream ends when the manager stops or cannot read its database. Read `GET /executions` and
  open the stream again after a wait; the console does so by itself, and polls every 2–3 seconds
  meanwhile. It does the same behind a proxy that does not pass streams on.
- A proxy must not collect the answer before passing it on. nginx is told so by a header
  (`X-Accel-Buffering: no`).

## Controlling a run

| Action | Route (manager) | Effect |
|--------|-----------------|--------|
| Pause | `POST /executions/{id}/pause` | Stops sending within about a second; jobs in flight finish. `409` if not running. |
| Resume | `POST /executions/{id}/resume` | Marks it `running` and starts a new dispatch loop, with the mode and rates the run was planned with. |
| Cancel | `POST /executions/{id}/cancel` | Moves the run to `cancelled` and marks every job no worker has started `cancelled`. `409` if already finished. |
| Retry failed | `POST /executions/{id}/retry-failed[?error_contains=text][&error_type=T]` | Requeues the failed jobs (optionally only those whose error contains the text, or whose error type is exactly `T`, as `GET /executions/{id}/errors?group=error_type` groups them), reopens the run and restarts dispatch. `409` while paused, and, with [run history](./history.md) on, when the run's failures cannot be copied to ClickHouse first (`?force=true` retries anyway). |
| Retry failed records | `POST /executions/{id}/retry-failed-records` | Runs only the records that [`on_error="keep"`](./failed-records.md) set aside again. `409` while paused or still planning, or while they belong to [a retry that has not sent anything yet](./failed-records.md#run-them-again). |
| Change rates | `PATCH /executions/{id}/rate-limit` | Changes the job and/or record rate while the run goes on. See [Changing a rate mid-run](#changing-a-rate-mid-run). `409` if already finished. |
| Force state | `PATCH /executions/{id}/state` | Administrative override: only `failed` (with `error_message`) or `cancelled`, from a non-terminal state. |

Notes:

- **Cancel** cannot interrupt a job that is already `running`; it finishes, so a little more data may be delivered after the call returns. Messages already in Kafka for cancelled jobs are skipped by the workers. The response includes `cancelled_jobs`.
- **Retry failed** re-runs each job from the start, so a job that failed after a partial write sends those records again, unless the run uses [`enable_duplicate_records = False`](./deduplication.md): then the records the destination had acknowledged are left out, but for records whose `dedup_key` is null.
- **A run that ends `failed`** by itself or by force leaves no job waiting: the jobs no worker had started are settled with it.
- **Force state** refuses every other state with `422`: `completed` is set by the system, `paused`/`running` by `/pause` and `/resume`, a retry by `/retry-failed`.
- **Pause during planning** cannot stop the planner halfway (its position in the source lives in memory): planning finishes, and nothing is dispatched until `/resume`.
- **A run stopped by an error** (the run itself, not one of its jobs) ends `failed`, and the jobs no worker had started fail with it (`The run stopped: ...`). **Retry failed** continues it with those jobs. If the error came while the run was still being planned, its jobs are `cancelled` instead: start a new run.

```bash
curl -X POST http://localhost:8001/executions/$ID/pause
curl -X POST http://localhost:8001/executions/$ID/resume
curl -X POST "http://localhost:8001/executions/$ID/retry-failed?error_contains=timeout"
curl -X PATCH http://localhost:8001/executions/$ID/state \
  -H "Content-Type: application/json" \
  -d '{"state": "failed", "error_message": "upstream outage, abandoned"}'
```

## How a run is dispatched

Planning and dispatch are two phases:

1. **Planning.** The manager runs the source's `split()` (or your `define_jobs`) and saves the jobs to PostgreSQL as it goes. Large sources stream: planning 2M documents does not hold them in memory.
2. **Dispatch.** One continuous loop per execution keeps up to `MAX_IN_FLIGHT_JOBS` jobs `dispatched` or `running` at a time, topping the window up as jobs finish. Each send first takes a rate-limit token.

The dispatch loop:

- has **no batch timeout**: slow or stopped workers never fail the run; it logs a warning every 10 minutes without progress instead;
- retries database errors with backoff (5 s doubling to 60 s), so a PostgreSQL restart only pauses dispatch;
- is held by **one manager at a time** through a heartbeated lease on the execution. If that manager dies, another takes over after `DRIVER_LEASE_SECONDS`. A manager restarting with the same hostname (a container restart) frees its own old leases at startup and resumes at once.

### Worker claims and redelivery

Before running a job a worker **claims** it in the database (`pending`/`dispatched → running`). Any other delivery of the same job (a Kafka redelivery after a rebalance, a re-send after a lease expired) finds it already claimed and is skipped, so a job never runs twice at the same time. The claim also fences the worker's later writes: a worker that stalled past its lease and lost the job to another worker sends nothing more and writes nothing.

On `SIGTERM` a worker **drains**: it stops taking messages, finishes and commits the job in hand, then leaves the consumer group. The Helm chart gives workers 120 seconds of termination grace.

### Leases and heartbeats

A running job's worker heartbeats every `JOB_HEARTBEAT_SECONDS`. The dispatch loop sweeps for jobs whose worker vanished:

- `running` with no heartbeat for `JOB_RUNNING_LEASE_SECONDS` → back to `pending` (re-run), or `failed` after `JOB_MAX_ATTEMPTS` claims;
- `dispatched` but never claimed for `JOB_DISPATCH_LEASE_SECONDS` → sent again.

A long job is never mistaken for a dead one as long as it heartbeats; a killed worker is noticed after about 5 minutes with the defaults. Keep the running lease at least three heartbeats long: both services log `job_lease_too_short` at startup otherwise.

### Job time limit

A job whose code never returns (a `fetch` on a dead connection, say) still heartbeats, so no lease
expires and it holds its worker. Set `JOB_TIMEOUT_SECONDS` on the workers
(`worker.jobTimeoutSeconds` in the Helm chart) to stop a job that runs longer than that. It is off
(`0`) by default.

- The job fails with `JobTimeoutError`, a `TimeoutError`, so [`job_retry`](./retries.md) retries it
  by default.
- Waiting for a record rate limit or for PostgreSQL does not count.
- `async` code is stopped and the worker goes on. A thread cannot be stopped: if synchronous code is
  still running a few seconds later, the worker exits and the platform (Kubernetes) restarts it.
- Set it well above your longest normal job. The worker logs `job_timed_out`, with the lines the
  code was at, and `worker_stuck_exit` when it exits.

### If the manager dies while planning

A plan cannot be continued, because the source's position is not saved. An execution whose manager stopped mid-planning is marked `failed` with *"The manager stopped while planning this execution… run it again"* once its planning lease has expired. Start a new run.

### Elasticsearch restarts

With the default `window_mode="snapshot"`, every job of an Elasticsearch run reads one point-in-time opened at planning. An Elasticsearch restart (or workers stopped longer than `pit_keep_alive`) destroys it, and every remaining job fails. For long runs use `window_mode="range"`, where each job opens its own point-in-time and only the jobs in flight fail; re-run them with `/retry-failed`. See [Elasticsearch source](../sources/elasticsearch.md).

## Rate limits

Rate limits are in **jobs per minute**. The rate for an execution is resolved in this order:

1. the `rate_limit` passed to the run request;
2. the rate already stored on the execution (when a restarted manager resumes it);
3. `define_rate_limit(runtime_params)` on the pipeline (returning `None` falls through);
4. the pipeline's `rate_limit` attribute.

Nothing set means **unlimited**; there is no global default.

```python
from reflowfy import AbstractPipeline, RuntimeParams


class EnvParams(RuntimeParams, total=False):
    env: str


class OrdersSync(AbstractPipeline[EnvParams]):
    name = "orders_sync"
    rate_limit = 120  # jobs per minute, unless overridden

    def define_rate_limit(self, runtime_params: EnvParams) -> float | None:
        if runtime_params.get("env") == "production":
            return 600
        return None  # fall back to rate_limit
```

The token bucket is **per execution**, so two runs of the same pipeline at once each get their own rate. The resolved rate is stored on the execution when it is planned.

### Records per minute

`record_rate_limit` (attribute, `define_record_rate_limit(runtime_params)`, or the run request's
`record_rate_limit`, in the same order as above) caps the **records sent** per minute, every worker
of the execution together. The manager creates one shared bucket for the execution; each worker
takes tokens from it right before it sends, about a second's worth at a time (at most 100), so a
busy worker touches the database about once a second, not once per record. Tokens a job leaves
unused stay with that worker for the run's next job, for at most a second, then go back to the
shared bucket. Over any window of `T` seconds a run sends at most about
`rate × T + one second's worth + one second's worth per worker`.

How a destination pays for its records:

| Destination | Paced |
|---|---|
| `kafka_destination`, `console_destination` | In slices of about a second's worth, each sent when its tokens are there. A failed slice is retried alone. |
| `s3_destination(per_record=True)` | In slices, as Kafka. |
| `s3_destination` (one object per job) | Waits for all the job's records' worth, then writes the object once. A [parked job](#long-jobs-park-between-slices) writes one object per slice. |
| `api_destination(per_record=True)` | Per request. A retried request does not pay again. |
| `api_destination` (one request per job) | **Refused**: the job fails with `RecordRateNotSupported` (not retried). One request cannot be paced per record; use `per_record=True`, or `rate_limit` (jobs per minute). |
| `pipeline_destination` | Not paced: the child run has its own limits. |
| A destination of your own | Takes the job's records' worth, then sends once. |

A record sent to two destinations (a list, `fan_out`) costs two tokens: it is two writes.

If the run is cancelled or failed while a job waits for tokens, the job stops sending and ends
`cancelled` (`record_rate_stopped` in its stats, counted as
`reflowfy_jobs_processed_total{status="record_rate_stopped"}`). A long job is
[parked between slices](#long-jobs-park-between-slices) rather than kept on its worker; one that
cannot be parked and whose records would take longer to send than 80% of the worker's Kafka poll
interval logs `record_rate_job_too_long`: plan smaller jobs.

Each limited job's `stats` show `record_rate_limit`, `record_rate_tokens` (records paid for),
`record_rate_sends` (paced sends: 1 for one batch, one per slice or request),
`record_rate_carried` (tokens it got from an earlier job's leftovers) and
`record_rate_wait_seconds`. `reflowfy_record_rate_wait_seconds_total{pipeline}` counts the time
spent waiting, so a throttled run is not mistaken for a slow destination.

`reflowfy test` sends at the same limits (see [its page](../cli/test.md#rate-limits)), so a
limited pipeline tried locally is as slow against the real destination as it is on the workers.

#### Long jobs park between slices

A worker runs one job at a time, so a job waiting for tokens keeps its worker. A job whose
records take longer than `RECORD_RATE_PARK_SECONDS` (30) to send at the run's rate does not wait
on its worker. Instead it is **parked**:

1. The first delivery fetches the job's records and saves them on the job's row, before it sends
   anything. If every transformation is a [per-record](../core-concepts/per-record-and-async.md)
   function, the records are saved as fetched and only the first slice is transformed. Otherwise the whole
   job is transformed first and its output is saved.
2. It sends one slice: about `RECORD_RATE_PARK_SECONDS` of the rate, at least one record.
3. It hands the job back: `pending`, with the position it reached and the time the bucket has
   its next token. The worker takes the next message meanwhile.
4. The manager sends the job again at that time, behind whatever other runs queued meanwhile.
   Any worker resumes it from the saved records without fetching again, transforms the next
   slice if the records were saved as fetched, asks `define_destination` again, and sends it.
5. The last slice completes the job.

For example, 1000 records in one job at 1 record a minute used to hold a worker for about 17
hours. Now each delivery sends one record and frees the worker until the next token, a minute
later. Measured with six such jobs on a pool of six workers, a job was on a worker 1.3% of the
time, each still sent one record a minute, and an unlimited run of 60 records finished in about
2 seconds. Before parking, five of those six jobs had sent nothing after 3 minutes, and the
unlimited runs had not finished after 60 seconds.

What it guarantees:

- **A crash re-sends one slice at most.** The records are saved before the first send, and each
  park saves only the position. A worker killed mid-slice leaves the job at its last saved
  position, so the [lease](#leases-and-heartbeats) re-run sends that slice again, never the
  records before it.
- **Every copy of the message resumes.** The position lives on the job's row, not in the Kafka
  message, so a late copy of the original message resumes the job too.
- **Started pipelines are started once.** [`start_pipeline`](./chaining.md)
  requests are saved with the records, and the child runs start when the last slice completes.
- **Deduplication claims each slice as it sends it.** A slice another job already sent is
  dropped, and the job parks on.
- **The run's end clears it.** A failed slice keeps the saved records, so `job_retry` or
  `/retry-failed` sends on from the position. A cancel drops them.
- **PostgreSQL holds the saved records.** By default each resume reads all of the job's saved
  records and sends one slice of them. For jobs of several MB, set `worker.parkChunks: true` in
  the Helm chart (`REFLOWFY_PARK_CHUNKS=1` on the workers): the records are then saved in parts
  of up to 100 records or 1 MiB, and a resume reads only the part it needs. Upgrade the manager
  and every worker to 1.1.18 or later before turning it on.
- **Each park resets the job's attempts**, so a long job is never failed by `JOB_MAX_ATTEMPTS`.
- **Parked jobs count as in flight.** They take their place in the run's
  [in-flight window](#jobs-in-flight-under-a-record-limit) and are sent first, so a run does not
  start every job it planned just to park them all.
- **A park after the run ended stops the job.** If the run was cancelled or failed while the
  slice was sending, the job ends `cancelled`, and its error says how many records were not
  sent.

A job is not parked, and keeps its worker as before, when it sends to a pipeline
(`pipeline_destination`), when its destination cannot be paced per record, or when its saved
records would not be JSON. Each case is logged as `record_rate_park_unavailable` with its
`reason`. `RECORD_RATE_PARK_SECONDS=0` turns parking off.

##### Records that grow in a transformation

A job may start as 200 ids and become 200 records of 5 MB. Write the step that builds the large
record per record, and PostgreSQL holds the ids only:

```python
from reflowfy import Record, RuntimeParams, transformation


@transformation(per_record=True)
def load_document(record: Record, runtime_params: RuntimeParams) -> Record:
    return {**record, "document": "x" * 5_000_000}
```

Measured with 200 such records at 5 a minute, the job's row held 2.7 KB and PostgreSQL used
4 MB. With the whole job transformed first, 60 of them already took 315 MB on the row and 1.6 GB
of PostgreSQL memory.

`transform_per_slice` on the pipeline class changes when this happens (1.2.0 or later):

| Value | Meaning |
|---|---|
| `None` (default) | Per slice when every transformation is a `@transformation(per_record=True)` function whose options are plain values (text, numbers, dates, or tuples of them), and every slice runs the same ones: the pipeline does not override `should_apply_transformation`, and `define_transformations` does not choose steps by looking at the records. |
| `True` | Always per slice. A batch transformation then gets one slice's records per call, and a `RecordTransformation` subclass starts its state again, so do not use it for a step that needs the whole job (a total, a sort, removing duplicates). Use it for a subclass that only shares a client. |
| `False` | The whole job is transformed first. |

When a job is transformed per slice:

- A record that fails in a later slice fails the job after the earlier slices were sent. A retry
  sends on from the position.
- `SkipJob` from a transformation in a later slice drops the records that are left. What was sent
  stays sent.
- Each slice starts from the job's own `runtime_params`. What a transformation writes there is not
  seen by the next slice.
- `define_destination` gets one slice's records. Its `start_pipeline` requests add up over the
  slices.
- `SkipJob` from `define_destination` for one slice ("nothing urgent in here") does not drop the
  job. The hook is asked again with all of the job's records, and only `SkipJob` for those drops
  what is left. The records are transformed again for that call, and if it asks for
  `start_pipeline`, the job fails, since the run would start once per slice: set
  `transform_per_slice = False` there.
- Large records that become much smaller are saved transformed, since that takes less space.
- A slice that becomes more records than one delivery may send makes the job fall back to being
  transformed whole.

Upgrade every worker before you rely on it: an older worker that picks up such a job fails it
rather than send records that were not transformed. `/retry-failed` sends it on.

What you see:

- **Logs.** `record_rate_plan_saved` (`plan_bytes`, a warning when more than 16 MiB of transformed
  records are saved), `job_parked` (records sent, records left, `resume_in_seconds`) and `job_resumed`.
- **Metric.** `reflowfy_jobs_processed_total{status="parked"}`, one count per park.
- **Job stats.** The job's `stats` add up all its deliveries, with `record_rate_parks`, and
  `transformed_per_slice` when each slice was transformed as it was sent. While the
  job is parked they also show `parked`, `records_left` and `resume_in_seconds`. The job row's
  `parked_sent` is the position.
- **Run stats.** `record_rate` in `/executions/{id}/stats` adds `jobs_parked` and `parks`.

#### Jobs in flight under a record limit

A job waiting for tokens keeps its worker busy, and a worker runs one job at a time. So a limited
run keeps only a few seconds of its rate in flight, leaving the other workers free for other
executions. Without that cap, all of its jobs (up to `MAX_IN_FLIGHT_JOBS`) could sit asleep on
every worker while other runs' jobs queued behind them.

- **How many.** About `RECORD_RATE_BACKLOG_SECONDS` (5) worth of records, counted in jobs of the
  size its finished jobs had. The manager reads their size as soon as the first job finishes,
  then every 30 seconds.
- **Lower bound.** Never fewer than `RECORD_RATE_JOBS_IN_FLIGHT` (2) jobs per 6000 records/min:
  one job sending and one queued behind it.
- **Upper bound.** Never more than `MAX_IN_FLIGHT_JOBS`.

For example, at 600 records/min the run starts with 2 jobs in flight. Once its jobs turn out to
hold 10 records each, it keeps 5. A [change of rate mid-run](#changing-a-rate-mid-run) moves the
cap, and lifting the limit brings back the full window. The manager logs
`record_rate_in_flight_capped` (with `in_flight_cap`, `record_rate_limit` and `records_per_job`)
whenever the cap changes, and `record_rate_in_flight_uncapped` when the limit is lifted.

The cap is per execution, so many limited runs at once can still fill the worker pool.

#### What the limit did to a run

- **Per job.** `record_rate_paced`, logged by the worker for each job that waited, carries
  `record_rate_limit`, `record_rate_tokens`, `record_rate_sends`, `record_rate_carried`,
  `wait_seconds`, `send_seconds` and the `records_per_minute` the job reached.
- **Per run.** When a limited run ends (completed, failed or cancelled), the manager logs
  `record_rate_summary` with `record_rate_jobs_limited`, `record_rate_jobs_waited`,
  `record_rate_jobs_stopped`, `record_rate_records` and `record_rate_wait_seconds`.
- **In the stats.** `/executions/{id}/stats` shows the same totals as `record_rate`, which is
  `null` for a run that never had a record limit:

```json
"record_rate": {"jobs_limited": 12, "jobs_waited": 9, "jobs_stopped": 0, "records": 240, "wait_seconds": 41.2, "jobs_parked": 0, "parks": 0}
```

### Changing a rate mid-run

In the [web console](./web-console.md#change-the-rate-limits-of-a-run), open the run and select
**Change limits**. With the API:

```bash
curl -X PATCH http://localhost:8001/executions/$ID/rate-limit \
  -H "Content-Type: application/json" \
  -d '{"record_rate_limit": 1200}'
```

The API service has the same route (`PATCH /executions/{id}/rate-limit` on `:8000`) and forwards
it. Give `rate_limit` (jobs per minute), `record_rate_limit` (records per minute) or both; a field
left out keeps its rate, and `0` or `null` lifts that limit. A running, paused or still-planning
execution can change; a finished one answers `409`, an unknown one `404`, an empty body `422`.

The change applies to **every job and record sent after it**, within about a second:

- the dispatch loop follows the new job rate (tokens already accrued are kept, up to the new
  burst);
- every job a worker starts from then on reads the run's record rate first, so jobs already
  queued in Kafka are paced too, and jobs already sending follow it at their next take;
- a record limit set on a run that had none applies to the jobs that start after it; a job
  already sending with no limit finishes unpaced;
- lifting the record limit lets waiting jobs send at once, and a batch `api_destination`
  (refused under a record limit) sends again.

The new rates are saved on the execution, so a resumed run keeps them, and the stats show
`rate_limit_changed_at`. The manager logs `rate_limit_changed` with the old and new rate.

## Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `EXECUTION_MODE` | `local` in the scaffolded compose | `local` or `distributed`, the manager's default mode. |
| `MAX_IN_FLIGHT_JOBS` | `1000` | Jobs `dispatched` or `running` at once per execution. |
| `RECORD_RATE_BACKLOG_SECONDS` | `5` | Seconds of its rate a [record-limited](#jobs-in-flight-under-a-record-limit) run keeps in flight. |
| `RECORD_RATE_PARK_SECONDS` | `30` | Manager and worker: seconds of records a [record-limited](#long-jobs-park-between-slices) job sends before it parks; `0` never parks. A value that is not a number stops the manager and the workers at startup. |
| `RECORD_RATE_JOBS_IN_FLIGHT` | `2` | Fewest jobs in flight per 6000 records/min for a record-limited run. |
| `CHECKPOINT_BATCH_SIZE` | `1000` | Jobs saved per planning group. A group whose jobs carry many records is written in several inserts of about 4 MiB, so a large push does not spike PostgreSQL's memory. |
| `DRIVER_LEASE_SECONDS` | `60` | How long before another manager takes over an execution's dispatch. |
| `JOB_HEARTBEAT_SECONDS` | `30` | Worker heartbeat interval for a running job. |
| `JOB_RUNNING_LEASE_SECONDS` | `300` | A running job without a heartbeat this long is re-run. |
| `JOB_DISPATCH_LEASE_SECONDS` | `3600` | A dispatched job never claimed this long is sent again. |
| `JOB_MAX_ATTEMPTS` | `3` | Claims before a job whose worker keeps vanishing is failed. |
| `JOB_TIMEOUT_SECONDS` | `0` | Worker: longest a job may run ([above](#job-time-limit)); `0` is no limit. |
| `JOB_LEASE_SWEEP_SECONDS` | `60` | How often the dispatch loop sweeps for expired leases. |
| `EXECUTION_RETENTION_HOURS` | `24` | Finished executions, their jobs and finished [DLQ entries](./scheduling.md#the-dlq-run-this-later) older than this are deleted; `0` keeps them. |
| `FAILED_EXECUTION_RETENTION_HOURS` | `168` | The same for an execution with a failed job (never shorter than the line above); `0` keeps them. |
