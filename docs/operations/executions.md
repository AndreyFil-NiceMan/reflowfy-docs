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
| `completed` | Every job has finished and none failed. |
| `failed` | At least one job failed, not every job finished, or the run was force-failed. |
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

### A run with failed jobs

A run whose jobs have all finished ends `completed` only if none failed. With one failed job
or more it ends `failed`, and its `error_message` says so:

```
3 of 120 jobs failed; see /executions/<id>/errors
```

A run that ends before every job finished is `failed` with
`Only 117 of 120 jobs finished; see /executions/<id>/stats`. Requeue the failed jobs with
[`/retry-failed`](#controlling-a-run).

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
curl -X POST "http://localhost:8000/pipelines/orders_sync/run?region=eu&mode=local"
```

- **Scalar parameters** (`str`, `int`, `float`, `bool`, and anything with `choices`) are query parameters. A choice that is an `int` or a `bool` is read from the text: `?shard=2&flag=true` for `Literal[1, 2]` and `Literal[True, False]`.
- **List and dict parameters** (for example a `PushPipeline`'s `records`) go in the JSON body. With no body at all, they get their declared defaults.
- `mode` is `local` or `distributed`. Left out, the manager uses its own `EXECUTION_MODE` (the local Docker stack runs `local`). `local` runs the jobs inside the manager process; `distributed` sends them to Kafka for the worker pool. The answer's `mode` is the mode the manager used.
- `rate_limit` overrides the pipeline's rate, in jobs per minute, and `record_rate_limit` its rate in records per minute.
- The route answers `200 OK` with the `execution_id` once the manager has taken the run; planning and dispatch go on in the background. (The manager's own `/run` below answers `202 Accepted`.)
- A parameter the pipeline does not declare (`?regoin=us`), a misspelt body field, or a JSON body sent to a pipeline that takes only query parameters answers `422` naming the parameter, instead of running on the defaults. This route checks more strictly than the manager's `/run` below.
- When the manager refuses the run (a `4xx`, for example an invalid parameter), the route answers with the manager's reason as `{"error": ...}` and no `execution_id`, since no execution was created.
- When the manager could not take the run (it refused the API's token, was unreachable, or answered an error and confirms it has no such execution), the route answers `502` with `{"error": ...}` and **no `execution_id`**: none exists. Only when the API could not ask the manager whether the run started does the `502` carry the `execution_id`, with an error saying to check `GET /executions/{id}/status` before running it again.

A pipeline in a subfolder (`pipelines/team_a/orders.py`) is served at `/pipelines/team_a/orders_sync/run`. `GET /pipelines` lists every pipeline with its parameters, folder and run path, and a `problems` list: project files that failed to load, pipelines whose construction raised, and pipeline names used by two classes. Such a pipeline has no run route; see [`reflowfy validate`](../cli/validate.md).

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
        "mode": "local"
      }'
```

| Field | Type | Description |
|-------|------|-------------|
| `pipeline_name` | `str` | Required. The pipeline's `name`. |
| `runtime_params` | `dict` | The pipeline's parameters. |
| `rate_limit` | `float` | Jobs per minute; `0` means unlimited. Must be a JSON number `>= 0`. |
| `record_rate_limit` | `float` | Records per minute, every worker together; `0` means unlimited. Must be a JSON number `>= 0`. |
| `mode` | `"local"` \| `"distributed"` | Defaults to the manager's `EXECUTION_MODE`. |
| `execution_id` | `str` | Optional; your own id. A duplicate answers `409`. |
| `enable_duplicate_records` | `bool` | Overrides the pipeline's [deduplication](./deduplication.md) setting for this run. |

An unknown field in the body answers `422`, so a misspelt field is not dropped silently. The
same holds for every request body the manager and the API take: `/run`, `/dlq/schedule`,
`PATCH /executions/{id}/state`, `PATCH /executions/{id}/rate-limit` and the schedule
pause/resume body. A rate must be a JSON number: `true` or `"60"` answers `422` (they used
to be read as `1` and `60`).

The answer is `202 Accepted` with the `execution_id`; planning and dispatch continue in the background. An unknown pipeline answers `404` and invalid parameters `422` right away, rather than failing later. On the manager's `/run`, a parameter the pipeline does not declare is ignored and reported in the response's `warnings` (so a typo like `totl=5` does not run silently on defaults); the API's per-pipeline route answers `422` instead. A `PushPipeline`'s `records` is its input, not an undeclared parameter, so a push run gets no such warning.

## Inspecting a run

| Route | Service | Returns |
|-------|---------|---------|
| `GET /executions?pipeline=&state=&limit=50&offset=0` | API, Manager | Executions, newest first, without their `runtime_params`. Filter by pipeline and/or state; page with `limit` (1–500, default 50) and `offset`. An unknown `state` answers `422`. Job counters are read live from the jobs table. |
| `GET /executions/{id}/status` | API | State, total/completed/failed jobs (deduplicated jobs count as completed), success rate, error message, `no_data`. |
| `GET /executions/{id}/stats` | Manager | Full statistics (below). |
| `GET /executions/{id}/jobs?state=&limit=&offset=` | Manager | Job rows, oldest first. Page with `limit`/`offset` on large runs. An unknown `state` answers `422` listing the job states (it used to answer an empty list). |
| `GET /executions/{id}/errors` | API, Manager | Failed jobs with error messages and tracebacks. |
| `GET /stats/overview`, `/stats/pipelines`, `/stats/pipelines/{name}`, `/stats/failures` | Manager | Aggregates across runs. |

`/executions/{id}/stats` includes:

- `state`, `total_jobs`, and job counts: `jobs_pending`, `jobs_dispatched`, `jobs_running`, `jobs_completed`, `jobs_failed`, `jobs_cancelled`, `jobs_retry_scheduled`, `deduplicated_jobs`. `jobs_dispatched` is cumulative: every job that has left the manager, whether it is sent, running or finished (completed, failed or deduplicated). It does not drop as jobs finish; `jobs_pending` and `jobs_running` show what is still to do;
- `checkpoints` (jobs are saved in groups of `CHECKPOINT_BATCH_SIZE`) and `current_checkpoint`;
- `runtime_params` (credentials masked; a push run shows `records` as `{"count": n}`), `rate_limit`, `record_rate_limit`, `rate_limit_changed_at` (set by a [change mid-run](#changing-a-rate-mid-run)), `error_message`;
- `no_data`: true when the run completed with nothing from its source ([above](#a-source-with-no-data));
- `parent_execution_id`, `depth` and `child_pipelines` (see [Chaining pipelines](./chaining.md));
- `hooks`: when the [lifecycle hook](./chaining.md#lifecycle-hooks) fired, finished, and its error if any.

Every row the API returns hides credentials: declared secret fields, credential-named keys (`password`, `token`, `Authorization`, ...) and passwords inside URLs.

Finished executions and their jobs are deleted after `EXECUTION_RETENTION_HOURS` (default `24`; `0` keeps them forever).

## Controlling a run

| Action | Route | Effect |
|--------|-----------------|--------|
| Pause | `POST /executions/{id}/pause` | Stops sending within about a second; jobs in flight finish. `409` if not running. |
| Resume | `POST /executions/{id}/resume` | Marks it `running` and starts a new dispatch loop. `404` for an unknown execution, `409` if not paused. |
| Cancel | `POST /executions/{id}/cancel` | Moves the run to `cancelled` and marks every job no worker has started `cancelled`. `409` if already finished. |
| Retry failed | `POST /executions/{id}/retry-failed[?error_contains=text]` | Requeues the failed jobs (optionally only those whose error contains the text), reopens the run and restarts dispatch. `404` for an unknown execution, `409` while paused. Also on the API service. |
| Change rates | `PATCH /executions/{id}/rate-limit` | Changes the job and/or record rate while the run goes on. See [Changing a rate mid-run](#changing-a-rate-mid-run). `409` if already finished. |
| Force state | `PATCH /executions/{id}/state` | Administrative override: only `failed` (with `error_message`) or `cancelled`, from a non-terminal state. Either one marks every job no worker has started `cancelled`, as `/cancel` does. |

Notes:

- The routes are the manager's (`:8001`). The API service (`:8000`) forwards `GET /executions`, `GET /executions/{id}/errors`, `POST /executions/{id}/retry-failed` (with `error_contains`) and `PATCH /executions/{id}/rate-limit` to it with the API token: the manager's `404`, `409` or `422` is passed on as it is, and any other error, or no answer, is a `502` `{"error": "Executions are unavailable"}`. A failed run's `error_message` points at `/executions/<id>/errors`, which the API now answers too. Pause, resume, cancel and force state are on the manager only.
- The answers of pause, resume, cancel and force state carry the execution with its job counters read live from the jobs table, as `GET /executions` does. (They used to show the counters saved at the last checkpoint, for example 0 completed while the run was going.)
- **Cancel** cannot interrupt a job that is already `running`; it finishes, so a little more data may be delivered after the call returns. Messages already in Kafka for cancelled jobs are skipped by the workers. The response includes `cancelled_jobs`.
- **Retry failed** re-runs each job from the start, so a job that failed after a partial write sends those records again, also with [`enable_duplicate_records = False`](./deduplication.md): a failed job released its dedup claims. A job reported `failed` after a Kafka send timeout may have written all its messages (delivery is at least once), so make the destination idempotent when a duplicate matters.
- **Force state** `failed` cancels the jobs no worker has started (they used to stay `pending` with nothing to run them); jobs already `running` finish. It refuses every other state with `422`: `completed` is set by the system, `paused`/`running` by `/pause` and `/resume`, a retry by `/retry-failed`.
- **Pause during planning** cannot stop the planner halfway (its position in the source lives in memory): planning finishes, and nothing is dispatched until `/resume`.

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
| `api_destination(per_record=True)` | Per request. A retried request does not pay again. |
| `api_destination` (one request per job) | **Refused**: the job fails with `RecordRateNotSupported` (not retried). One request cannot be paced per record; use `per_record=True`, or `rate_limit` (jobs per minute). |
| `pipeline_destination` | Not paced: the child run has its own limits. |
| A destination of your own | Takes the job's records' worth, then sends once. |

A record sent to two destinations (a list, `fan_out`) costs two tokens: it is two writes.

If the run is cancelled or failed while a job waits for tokens, the job stops sending and ends
`cancelled` (`record_rate_stopped` in its stats, counted as
`reflowfy_jobs_processed_total{status="record_rate_stopped"}`). A job whose records would take
longer to send than 80% of the worker's Kafka poll interval logs `record_rate_job_too_long`: plan
smaller jobs.

Each limited job's `stats` show `record_rate_limit`, `record_rate_tokens` (records paid for),
`record_rate_sends` (paced sends: 1 for one batch, one per slice or request),
`record_rate_carried` (tokens it got from an earlier job's leftovers) and
`record_rate_wait_seconds`. `reflowfy_record_rate_wait_seconds_total{pipeline}` counts the time
spent waiting, so a throttled run is not mistaken for a slow destination.

### Changing a rate mid-run

```bash
curl -X PATCH http://localhost:8001/executions/$ID/rate-limit \
  -H "Content-Type: application/json" \
  -d '{"record_rate_limit": 1200}'
```

The API service has the same route (`PATCH /executions/{id}/rate-limit` on `:8000`) and forwards
it. Give `rate_limit` (jobs per minute), `record_rate_limit` (records per minute) or both; a field
left out keeps its rate, and `0` or `null` lifts that limit. The answer's `new` shows a lifted
limit as `null`, while the execution row and `/executions/{id}/stats` store it as `0`: both mean
no limit (the `0` keeps a resumed run from falling back to the pipeline's own rate). A running, paused or still-planning
execution can change; a finished one answers `409`, an unknown one `404`, an empty body `422`. A rate that is not a
JSON number (`true`, `"60"`) answers `422`.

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
| `CHECKPOINT_BATCH_SIZE` | `1000` | Jobs saved per planning group. |
| `DRIVER_LEASE_SECONDS` | `60` | How long before another manager takes over an execution's dispatch. |
| `JOB_HEARTBEAT_SECONDS` | `30` | Worker heartbeat interval for a running job. |
| `JOB_RUNNING_LEASE_SECONDS` | `300` | A running job without a heartbeat this long is re-run. |
| `JOB_DISPATCH_LEASE_SECONDS` | `3600` | A dispatched job never claimed this long is sent again. |
| `JOB_MAX_ATTEMPTS` | `3` | Claims before a job whose worker keeps vanishing is failed. |
| `JOB_LEASE_SWEEP_SECONDS` | `60` | How often the dispatch loop sweeps for expired leases. |
| `EXECUTION_RETENTION_HOURS` | `24` | Finished executions and jobs older than this are deleted; `0` keeps them. |
