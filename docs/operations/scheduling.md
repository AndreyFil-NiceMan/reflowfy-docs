---
description: "Start runs on a cron schedule declared on the pipeline, or queue a run for later through the DLQ endpoints; pause and resume schedules."
sidebar_position: 4
---

# Scheduling

Reflowfy can start runs on its own in two ways:

- **Cron schedules** declared on a pipeline class: run this pipeline every day at 02:00 with these params.
- **The DLQ queue**: run this pipeline once, later, with these params.

Both live on the manager and start ordinary executions, which you control like any other run (see [Executions](./executions.md)).

## Cron schedules

Declare `schedules` on the pipeline: a list of `ScheduledRun`, each with a unique name, a 5-field cron expression and its own params.

```python
from reflowfy import AbstractPipeline, RuntimeParams, ScheduledRun


class ReportParams(RuntimeParams, total=False):
    scope: str


class DailyReport(AbstractPipeline[ReportParams]):
    name = "daily_report"
    schedules = [
        ScheduledRun(name="morning", cron="0 6 * * *", params={"scope": "fast"}),
        ScheduledRun(name="nightly", cron="30 1 * * *", params={"scope": "full"}),
    ]
    ...
```

| Field | Description |
|-------|-------------|
| `name` | Unique per pipeline. Shows in logs and in the execution id (`sched-<name>-<hex>`). |
| `cron` | 5-field cron: minute, hour, day of month, month, day of week, or an alias such as `@daily`. Any other number of fields is refused (a 6-field expression with seconds would fire every second). |
| `params` | The runtime params of each run, validated like a `/run` request. |

How schedules behave:

- **Times are UTC.** For 02:00 local time, convert it.
- Schedules are validated when the class is defined: a duplicate name or an invalid cron expression raises immediately. So does a cron that never fires because no date matches it, such as `0 0 31 2 *` (February 31st): `ValueError: ... never fires: no date matches it`. It used to pass, then stop the manager's scheduler at startup, so no schedule of the project ran.
- On startup the manager syncs the declared schedules to the database: new ones are added, a changed cron expression recomputes the next run, a schedule no longer in the code is disabled.
- The scheduler polls every `PIPELINE_SCHEDULER_POLL_INTERVAL_SECONDS` (default `30`). A schedule that came due while the manager was down fires **once** on the next poll; missed ticks are not replayed.
- Runs may **overlap**: a new tick fires even if the previous run of the same pipeline is still going.
- A run that cannot start (the params are no longer valid, the pipeline is gone) is logged as `schedule_trigger_error`, and the schedule still moves on to its next time. [`reflowfy validate`](../cli/validate.md) (and `GET /pipelines` `problems`) reports a schedule whose params the pipeline refuses, an undeclared key included, before you deploy.
- A manual `/run` of a scheduled pipeline pushes the next scheduled run out by one interval.

### Pausing and resuming

| Route | Effect |
|-------|--------|
| `POST /schedules/{pipeline}/pause` | Pause every schedule of the pipeline. Optional body `{"reason": "..."}`; any other field answers `422`. |
| `POST /schedules/{pipeline}/resume` | Resume them. |
| `POST /schedules/{pipeline}/{schedule}/pause` | Pause one named schedule. |
| `POST /schedules/{pipeline}/{schedule}/resume` | Resume one named schedule. |
| `GET /schedules`, `GET /schedules/{pipeline}` | List schedules with their `paused` state and next run time. |
| `GET /schedules/{pipeline}/stats` | Execution history counts for a scheduled pipeline (manager only). |

These routes exist on both the manager and the public API service (which forwards them to the manager with the API token).

```bash
curl -X POST http://localhost:8000/schedules/daily_report/nightly/pause \
  -H "Content-Type: application/json" \
  -d '{"reason": "warehouse migration"}'

curl -X POST http://localhost:8000/schedules/daily_report/resume
```

- A pause **survives restarts and redeploys**. The manager logs `schedule_still_paused` at startup for each declared schedule that is still paused, so a forgotten pause does not look like a broken scheduler.
- Pausing a schedule that is already paused changes nothing; the response's `changed` lists the schedules this call actually paused or resumed.
- On resume, the next run is the next cron time **from now**, so a schedule paused past its time does not fire immediately.
- A paused pipeline can still be run manually with `/run`.

## The DLQ: "run this later"

Despite the name, the DLQ is **not a failure sink**: nothing is put there automatically when a job fails. It is a queue of deferred runs: "run pipeline X with these params in N minutes". For failed jobs use [`job_retry`](./retries.md) or [`/retry-failed`](./executions.md#controlling-a-run).

Schedule a deferred run on the manager:

```bash
curl -X POST http://localhost:8001/dlq/schedule \
  -H "Content-Type: application/json" \
  -d '{
        "pipeline_name": "orders_sync",
        "job_payload": {"region": "eu"},
        "delay_minutes": 30
      }'
```

| Field | Description |
|-------|-------------|
| `pipeline_name` | The pipeline to run. An unregistered pipeline answers `404`. |
| `job_payload` | The **runtime params** of the run, checked as `/run` checks them: params the pipeline refuses answer `422`. A key the pipeline does not declare is accepted but ignored by the run, so the answer carries `warnings` (see below). |
| `delay_minutes` | When to run it, in minutes from now. Defaults to `DLQ_DEFAULT_DELAY_MINUTES` (60). `0` or a negative value makes the entry due at once: it runs at the scheduler's next poll. |

Any other field answers `422`. There is no `scheduled_at`: give the delay in `delay_minutes`.

The answer (`201`) is the new entry. When `job_payload` holds keys the pipeline does not declare (a typo the deferred run would silently ignore), it also has `warnings`, with the same hint `/run` gives, and the manager logs `dlq_undeclared_params` (key names only, never values):

```json
{"id": 12, "pipeline_name": "orders_sync", "status": "pending", "...": "...",
 "warnings": ["parameters ignored, not declared by orders_sync: 'regoin' (did you mean 'region'?); it declares region"]}
```

A pipeline that declares no parameters accepts any key without a warning.

When the entry is due, the DLQ scheduler starts an ordinary execution with those params and marks the entry `completed`. The execution's `runtime_params` also hold `_dlq_source: true` and `_dlq_job_ids` (the DLQ entries it ran), so a hook or step can tell a DLQ run apart, and undeclared keys of `job_payload` stay in them as sent: kept, but not read by the pipeline's parameter handling. Due entries of the same pipeline with identical params become one execution; different params get one execution each. If the run cannot be started, the entry is retried with a backoff, and after `DLQ_MAX_RETRIES` (5) attempts it is moved to the archive.

| Route (manager) | Purpose |
|-----------------|---------|
| `POST /dlq/schedule` | Add an entry. |
| `GET /dlq/jobs?pipeline_name=&status_filter=&limit=&offset=` | List entries. |
| `GET /dlq/jobs/{id}` | One entry. |
| `DELETE /dlq/jobs/{id}` | Cancel a `pending` entry (`400` if it already ran). |
| `POST /dlq/jobs/{id}/dispatch` | Run one entry now; returns its `execution_id`, and `execution_ids` as the pipeline route does. |
| `POST /dlq/pipelines/{name}/dispatch` | Run all pending entries of a pipeline now; returns the `execution_ids`. |
| `GET /archive/jobs`, `GET /archive/jobs/{id}` | Entries that ran out of attempts. |
| `GET /stats/dlq` | Counts. |

Entry states are `pending`, `completed` and `cancelled`.

## Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `PIPELINE_SCHEDULER_POLL_INTERVAL_SECONDS` | `30` | How often cron schedules are checked. |
| `DLQ_POLL_INTERVAL_SECONDS` | `900` | How often due DLQ entries are checked. |
| `DLQ_DEFAULT_DELAY_MINUTES` | `60` | Delay when `delay_minutes` is omitted. |
| `DLQ_MAX_RETRIES` | `5` | Start attempts before a DLQ entry is archived. |

## Observability

- Schedules: `schedule_trigger`, `schedule_dispatched`, `schedule_trigger_error`, `schedule_paused`, `schedule_resumed`, `schedule_still_paused`.
- DLQ: `dlq_scheduled`, `dlq_dispatched`, `dlq_rescheduled`, `dlq_archived`, `dlq_cancelled`; the gauge `reflowfy_dlq_depth`.

Logs carry the pipeline and schedule names, never parameter values or the pause reason.
