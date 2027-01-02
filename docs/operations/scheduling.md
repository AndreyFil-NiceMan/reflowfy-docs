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
| `cron` | 5-field cron: minute, hour, day of month, month, day of week. |
| `params` | The runtime params of each run, validated like a `/run` request. |

How schedules behave:

- **Times are on the pipeline's clock**, Israel time unless the pipeline says otherwise ([below](#the-time-zone-of-a-schedule)).
- Schedules are validated when the class is defined: a duplicate name, an invalid cron expression, a name over 255 characters or with a control character, or params that are not JSON (a `date`, say: write it as text) raise immediately.
- On startup the manager syncs the declared schedules to the database: new ones are added, a changed cron expression recomputes the next run, a changed `timezone` moves the schedule to the new clock (its next run is the earlier of the two), a schedule no longer in the code is disabled. One declared again later counts from now (`schedule_reenabled`): a time that passed while it was gone does not fire. Until the schedules were read, and while the database refuses one of them (`schedule_refused`; the others go on), the manager's `/health` says `degraded` and names the Pipeline Scheduler.
- The scheduler polls every `PIPELINE_SCHEDULER_POLL_INTERVAL_SECONDS` (default `30`). A schedule that came due while the manager was down fires **once** on the next poll; missed ticks are not replayed.
- Runs may **overlap**: a new tick fires even if the previous run of the same pipeline is still going.
- A run that cannot start (the params are no longer valid, the pipeline is gone) is logged as `schedule_trigger_error`, and the schedule still moves on to its next time.
- A manual `/run` of a scheduled pipeline is a run of its own: the schedule fires at its next time as if it had not happened.

### The time zone of a schedule

`0 6 * * *` starts at 06:00 in the `timezone` of the pipeline, summer and winter. Without one it is Israel time, `Asia/Jerusalem`:

```python
class DailyReport(AbstractPipeline[ReportParams]):
    name = "daily_report"
    timezone = "Europe/London"
    schedules = [ScheduledRun(name="morning", cron="0 6 * * *", params={"scope": "fast"})]
```

The same `timezone` is the clock of the pipeline's [`datetime` parameters](../core-concepts/pipelines/pipeline-parameters.md#a-moment). `GET /schedules` names it, and the web console shows it beside the cron. `next_run_at` and `upcoming_runs` are in UTC.

On the two nights a year the clock changes, in Israel:

| Cron | The clock goes forward | The clock goes back |
|---|---|---|
| `0 6 * * *` | 06:00 | 06:00 |
| `30 2 * * *`, a time that is skipped | 03:00, once | 02:30, once |
| `30 1 * * *`, a time that comes twice | 01:30 | once, at the first 01:30 |
| `0 * * * *`, `*/30 * * * *`, `@hourly` | goes on in real time | goes on in real time, through both hours |

:::warning Upgrading from 1.3.5 or older

Until 1.3.5 every cron was read in UTC. At the first start of the newer version each schedule moves to its pipeline's zone, so `0 6 * * *` starts at 06:00 in Israel, two or three hours earlier than before. To keep the old times, set `timezone = "UTC"` on the pipeline before you upgrade.

The manager logs `schedule_updated` for each schedule that moves. Its next run is the earlier of the old time and the new one, so no day is left without its run. Two exceptions:

- **A zone west of the old one**, such as UTC to `America/New_York`: a daily schedule can run twice within a day, at its old time and at its new one. Pause it until the new time has passed if it must not.
- **A schedule paused during the upgrade** counts from the moment you resume it. If today's time on the new clock has already passed and today's run was not made before the upgrade, start it by hand.

A pipeline that works out "today" with `date.today()` gets the day in UTC. At 02:00 in Israel that is yesterday in summer, so write `datetime.now(ZoneInfo("Asia/Jerusalem")).date()`.

:::

### Pausing and resuming

| Route | Effect |
|-------|--------|
| `POST /schedules/{pipeline}/pause` | Pause every schedule of the pipeline. Optional body `{"reason": "..."}`. |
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
        "delay_minutes": 30,
        "record_rate_limit": 600,
        "reason": "replay at a rate the CRM can take"
      }'
```

| Field | Description |
|-------|-------------|
| `pipeline_name` | The pipeline to run. An unregistered pipeline answers `404`. |
| `job_payload` | The **runtime params** of the run. |
| `delay_minutes` | When to run it. Defaults to `DLQ_DEFAULT_DELAY_MINUTES` (60). |
| `rate_limit` | The run's rate in jobs per minute, `>= 0`; `0` means unlimited. Left out, the pipeline's own. |
| `record_rate_limit` | The run's rate in records per minute, `>= 0`; `0` means none. Left out, the pipeline's own. |
| `reason` | Optional; why the run is queued, at most 500 characters. It becomes the [run's reason](./executions.md#the-reason-for-a-run). |

When the entry is due, the DLQ scheduler starts an ordinary execution with those params, rates and reason, and marks the entry `completed`. If the run cannot be started, the entry is retried with a backoff, and after `DLQ_MAX_RETRIES` (5) attempts it is moved to the archive.

Due entries of the same pipeline become one execution when their params and both rates are equal;
otherwise each distinct set gets its own. The reason does not keep entries apart: the execution gets
the different reasons joined with `; `, cut to 500 characters.

Every entry the routes return, archived ones too, has its `rate_limit`, `record_rate_limit` and
`reason`, `null` where none was given.

| Route (manager) | Purpose |
|-----------------|---------|
| `POST /dlq/schedule` | Add an entry. |
| `GET /dlq/jobs?pipeline_name=&status_filter=&limit=&offset=` | List entries, the last queued first; `sort=settled` puts the last to run or be cancelled first. `compact=true` gives pushed records as their number. |
| `GET /dlq/jobs/{id}` | One entry. |
| `DELETE /dlq/jobs/{id}` | Cancel a `pending` entry (`400` if it already ran). |
| `POST /dlq/jobs/{id}/dispatch` | Run one entry now. |
| `POST /dlq/pipelines/{name}/dispatch` | Run all pending entries of a pipeline now; returns the `execution_ids`. `400` with the reason when they cannot start. |
| `GET /archive/jobs`, `GET /archive/jobs/{id}` | Entries that ran out of attempts. The list takes `compact=true` too. |
| `GET /stats/dlq` | Counts. |

Entry states are `pending`, `completed` and `cancelled`.

Completed and cancelled entries are deleted after `EXECUTION_RETENTION_HOURS`, archived ones after `DLQ_ARCHIVE_RETENTION_HOURS`. A `pending` entry is never deleted.

## Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `PIPELINE_SCHEDULER_POLL_INTERVAL_SECONDS` | `30` | How often cron schedules are checked. |
| `DLQ_POLL_INTERVAL_SECONDS` | `900` | How often due DLQ entries are checked. |
| `DLQ_DEFAULT_DELAY_MINUTES` | `60` | Delay when `delay_minutes` is omitted. |
| `DLQ_MAX_RETRIES` | `5` | Start attempts before a DLQ entry is archived. |
| `EXECUTION_RETENTION_HOURS` | `24` | Completed and cancelled entries older than this are deleted, like finished executions. `0` keeps everything, the archive too. |
| `DLQ_ARCHIVE_RETENTION_HOURS` | `720` | Archived entries older than this are deleted; `0` keeps them. |

## Observability

- Schedules: `schedule_trigger`, `schedule_dispatched`, `schedule_trigger_error`, `schedule_paused`, `schedule_resumed`, `schedule_still_paused`.
- DLQ: `dlq_scheduled`, `dlq_dispatched`, `dlq_rescheduled`, `dlq_archived`, `dlq_cancelled`; the gauge `reflowfy_dlq_depth`.

Logs carry the pipeline and schedule names, never parameter values, or the reason of a pause or of a DLQ entry.
