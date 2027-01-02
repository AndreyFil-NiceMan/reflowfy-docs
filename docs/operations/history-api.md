---
sidebar_position: 8
---

# Reading the history: `/analytics/*`

Once [run history](./history.md) is copied to ClickHouse, the API answers questions about it:
what ran last week, which step is slow, which error keeps coming back. Every route is on the
public API (the same token as the rest) and is read-only.

```bash
curl -H "Authorization: Bearer $REFLOWFY_API_TOKEN" \
  "$API/analytics/pipelines?from=2026-12-01T00:00:00Z"
```

## The routes

| Route | Answers |
|---|---|
| `GET /analytics/status` | how far the copy is: each table's position, lag and rows in flight, who copies, the last failure. `live_hours` says for how many hours after its end Postgres keeps a run (`EXECUTION_RETENTION_HOURS`), or longer with a failed job, and is `null` when it keeps runs for ever |
| `GET /analytics/overview` | jobs by outcome and records out, per hour and in total; the pipelines that failed most |
| `GET /analytics/errors` | failures of every pipeline by error type, most failures first: the numbers of the per-pipeline route below, the pipelines, and `over_time`, the failures in each of `parts` (24) equal parts of the range |
| `GET /analytics/pipelines` | per pipeline: runs by state, success rate, jobs whose latest ending failed (`failures`), records, job p50/p95 time, last run, jobs per day |
| `GET /analytics/pipelines/{name}/timeseries` | one number over time. `metric`: `jobs`, `records_out`, `failures`, `p95_duration`. `interval`: `5m`, `15m`, `1h`, `6h`, `1d` |
| `GET /analytics/pipelines/{name}/errors` | failures by error type: how many, in how many runs, first and last seen, a sample message, and `over_time`, the failures in each of `parts` (24) equal parts of the range. `failed_jobs` counts the jobs that are still failed, each under the type of its last failure in the range. `sample_message`, `sample_job_id` and `sample_execution_id` are of the newest job that is still failed; when none is, the message is of the newest failure and the other two are null |
| `GET /analytics/pipelines/{name}/steps` | each step: p50/p95/p99 time, records in/out, how many it skipped; slowest first |
| `GET /analytics/pipelines/{name}/skip-reasons` | why records were skipped (per step) and why jobs were dropped |
| `GET /analytics/executions` | the runs, newest first, each with its job counts (`total_jobs`, `jobs_completed`, `jobs_failed`, `deduplicated_jobs`) and record counts (`records_in`, `records_out`, `records_skipped`, `records_deduplicated`), counted as `GET /executions` counts them (`jobs_completed` includes deduplicated jobs and jobs dropped with `SkipJob`), so a run's numbers stay the same once it is read from the history. Filters and order: `pipeline`, `state`, `triggered_by`, `jobs`, `id`, `active_since`, `sort` and `order`, as [`GET /executions/page`](./executions.md#listing-runs) takes them |
| `GET /analytics/executions/counts` | how many runs that list has: `total`, and for each choice of a filter how many it has with the other filters as they are |
| `GET /analytics/executions/{id}` | one run: its row (with the same counts), jobs by outcome, the spread of job times, the slowest jobs |
| `GET /analytics/executions/{id}/jobs` | its jobs. Filters: `outcome`, `error_type` |
| `GET /analytics/executions/{id}/lineage` | the runs it started with `start_pipeline`, and the runs those started |
| `GET /analytics/jobs/{job_id}` | every finished attempt of a job, newest first, each with its steps. Add `execution_id` when you know it: the read is faster |

`GET /analytics/jobs/{job_id}/trace` and `GET /analytics/system` need
[telemetry](./observability.md#traces-and-metrics-in-clickhouse); without it they answer
`{"available": false, "reason": "…"}`.

## Time ranges

Routes that look over time take `from` and `to` (UTC; a time without a zone is read as UTC).
Without them the range is the last 24 hours. A range may not start further back than the
history is kept: `ANALYTICS_RETENTION_DAYS`, or `ANALYTICS_MAX_RANGE_DAYS` when you set a
shorter limit. Asking for more is a `422` that says the limit.

A time series returns at most 2000 points; a finer `interval` over a long range is a `422`.
An interval of an hour or more is read from the hourly totals, a finer one from the jobs
themselves. Either way only the jobs of the asked range count, to the millisecond.

Jobs cancelled before they ran are in `jobs_by_outcome` alone: they are left out of totals,
success rates and durations. Records a job wrote before it was cancelled count in `records_out`.

A rate is rounded down, so a success rate of `1.0` means that every job (in `/analytics/pipelines`,
every run) succeeded. In the answers by error type, an error stored without a type is `unknown`; a job's
own `error_type` is then `null`.

## Pages

`/analytics/executions` and `/analytics/executions/{id}/jobs` return `limit` rows (50 by
default, at most 200) and a `next_cursor`. Pass it back as `cursor` for the next page, with
the same `sort` and `order`; `null` means that was the last one.

## Runs that are not copied yet

A run is copied when it ends. So that the list is never missing the newest runs,
`/analytics/executions` also reads Postgres: a run still open, or ended a moment ago, is in the
list with `"source": "live"`; a copied one has `"source": "history"`. A run is never listed
twice.

A run's `reason` is there only while Postgres has the run.

A run that was retried after it ended has `idle_periods`: when it ended and when the retry opened
it again. `sort=duration` leaves that time out. The history keeps them, and the run's `records_failed`,
from version 3 of its tables, which [`reflowfy analytics init`](../deployment/upgrading.md#6-check-it-and-go-on)
adds after an upgrade. For a run copied before that:

- both are there only while Postgres has the run. After that, the run seems to have taken all the time
  from its creation to its last end;
- `sort=duration` leaves the time out only for the 200 retried runs of the range that lay ended for
  longest. Any other is sorted as if it had run all that time.

The routes for one run (`/analytics/executions/{id}` and below) read history only. For a run
that has not ended they answer `404` and say so; use `/executions/{id}/stats` for it.

## Failures and failed jobs

A job that failed, was retried with `/retry-failed` and failed again is in history twice, one
row each time it ended. In the overview, `/analytics/pipelines` and its timeseries, such a job counts
once, by its latest ending and at the time of that ending. While it runs again it still counts by the ending
before. Job times (p50, p95) are of every ending. Elsewhere the answers keep two numbers apart:

- **failures**: by error type and for one run, every failed attempt, also those that
  [`job_retry`](./retries.md) ran again. By error type, a job counts with its last five failures at most;
- **failed jobs**: the jobs whose latest ending is in the range and failed.

## What the answers mean when something is off

| Status | Means |
|---|---|
| `404` on every route, with a hint | history is off (`ANALYTICS_ENABLED`); see [Run history](./history.md#turn-it-on) |
| `404` on one run or job | not in history: still running, not copied yet (see `/analytics/status`), or older than the retention |
| `422` | the request cannot be answered as asked: a range past the limit, an unknown `metric`, `interval`, `state`, `triggered_by` or `outcome`, a cursor this API did not give, a time before 1970 or after 2298 |
| `503` | ClickHouse did not answer, or refused the query. Runs are not affected; `/analytics/status` still answers (it reads Postgres) and names the copy's last failure |

## A read-only user

By default the routes read as the user that writes. Give them their own user that may only
`SELECT`:

```sql
CREATE USER reflowfy_reader IDENTIFIED BY '...';
GRANT SELECT ON reflowfy.* TO reflowfy_reader;
```

| Variable | Default | |
|---|---|---|
| `CLICKHOUSE_QUERY_USER` / `CLICKHOUSE_QUERY_PASSWORD` | the writer | the user the `/analytics/*` routes read as |
| `ANALYTICS_MAX_RANGE_DAYS` | the retention | the longest range one request may ask for |
| `ANALYTICS_QUERY_TIMEOUT_SECONDS` | `10` | ClickHouse stops a query after this long (a `503`) |
| `ANALYTICS_MAX_RESULT_ROWS` | `100000` | ClickHouse refuses a query that would return more (a `503`) |

With Helm: `clickhouse.users.reader` and `clickhouse.readerPassword` (or the key
`reader-password` in `clickhouse.existingSecret`), `analytics.maxRangeDays`,
`analytics.queryTimeoutSeconds`, `analytics.maxResultRows`. Only the manager needs them.

Grant `SELECT` as above rather than putting the user under a `readonly = 1` profile: the
reads set their own limits, which such a profile forbids (every route would answer `503`).

Whoever the user is, every query runs read-only, with that time and row limit, and takes the
values of your request as parameters, never as part of the statement.

## Watching it

Metrics, labelled `query` (the route's read, such as `pipelines` or `execution_jobs`):
`reflowfy_analytics_query_seconds` and `reflowfy_analytics_query_errors_total`. A failed
query logs `analytics_query_failed` with the error's type.
