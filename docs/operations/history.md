---
sidebar_position: 7
---

# Run history (ClickHouse)

Postgres keeps a finished execution and its jobs for a day (a week when a job failed), then
deletes them. To keep history longer, the manager can copy every finished run to **your**
ClickHouse. Reflowfy never deploys, backs up or upgrades ClickHouse: you point it at one.

Postgres stays the source of truth. Nothing in a run waits on ClickHouse: if ClickHouse is
down, runs go on and the copy catches up when it is back.

With history on, the [web console](./web-console.md) reads it too: the Overview's timeline goes back
as far as the history does, and there are each pipeline's success rate and p95 job time in the
Pipelines list, a pipeline's trends, slowest steps and errors, and runs Postgres no longer holds,
down to each job's attempts, errors, steps and [trace](./observability.md#traces). Such a run cannot
be retried: its jobs are gone from Postgres.

## What is copied

| Table | One row per | Holds |
|---|---|---|
| `executions` | finished execution | state, trigger, mode, job counts by outcome, record counts, rate limits, errors, the run's params (redacted; a push run's records only as a count) |
| `job_outcomes` | job run | outcome (`completed`, `failed`, `deduplicated`, `cancelled`, `skipped`), error type and message, a cut traceback, attempts and retries, records in/out/skipped/deduplicated, durations, destination |
| `job_steps` | step of a job run | step name, mode, records in/out, duration, skip reasons |
| `pipeline_starts` | child run asked by `start_pipeline` | parent, child, target pipeline, status, record count |
| `pipeline_hourly` | pipeline, hour and outcome | job and record counts, filled as rows arrive |

A job retried with `/retry-failed` keeps both rows: the first failure and the retry.
Credentials are masked as the API shows them. History is kept `ANALYTICS_RETENTION_DAYS`
(30) days.

## Turn it on

1. Make the tables once, with a user that may create them:

   ```bash
   CLICKHOUSE_URL=https://ch.internal:8443 CLICKHOUSE_USER=admin CLICKHOUSE_PASSWORD=... \
     reflowfy analytics init
   ```

   Or hand the statements to your DBA: `reflowfy analytics init --print-sql`. See
   [`reflowfy analytics`](../cli/analytics.md).

2. Give the manager a user with `INSERT` and `SELECT` on the database, and turn the copy on:

   | Variable | Default | |
   |---|---|---|
   | `ANALYTICS_ENABLED` | off | `true` to copy |
   | `CLICKHOUSE_URL` | | ClickHouse's HTTP interface (`http://` or `https://`) |
   | `CLICKHOUSE_USER` / `CLICKHOUSE_PASSWORD` | `default` / empty | the writer |
   | `CLICKHOUSE_DATABASE` | `reflowfy` | |
   | `CLICKHOUSE_CLUSTER` | | the cluster's name, when ClickHouse has several servers ([below](#clickhouse-with-several-servers)) |
   | `CLICKHOUSE_CA_CERTS` | | a CA file for `https` |
   | `ANALYTICS_RETENTION_DAYS` | `30` | the tables' TTL; run `init` again after changing it |
   | `ANALYTICS_SYNC_INTERVAL_SECONDS` | `10` | how often the manager copies (and at once when a run ends) |
   | `ANALYTICS_SYNC_BATCH` | `10000` | rows per insert |
   | `ANALYTICS_MAX_HOLD_HOURS` | `72` | how long Postgres keeps a run not yet copied past its purge; `0` = no wait |
   | `ANALYTICS_TRACEBACK_MAX_CHARS` | `4000` | of a failed job's traceback |

   Only the manager needs these. With Helm, set `clickhouse.endpoint`, `clickhouse.writerPassword`
   (or `clickhouse.existingSecret`) and `analytics.enabled: true`
   ([Kubernetes](../deployment/kubernetes.md#run-history-in-clickhouse)). With Compose,
   `docker compose --profile analytics up -d` adds a local ClickHouse
   ([Docker Compose](../deployment/docker-compose.md#run-history-in-clickhouse)).

3. Check it: `reflowfy analytics status` exits 0 when every table is there and ready.

To read the history back over HTTP, see [Reading the history](./history-api.md).

The manager does not create or change tables. If they are missing it copies nothing and logs
`analytics_sync_failed` naming them, until `reflowfy analytics init` runs.

**After an upgrade, run `reflowfy analytics init` again** when `reflowfy analytics status` says a
version is not applied. Until then the manager copies nothing (and keeps the runs in PostgreSQL, up
to `ANALYTICS_MAX_HOLD_HOURS`); it catches up afterwards.

## ClickHouse with several servers

Set `CLICKHOUSE_CLUSTER` to the cluster's name (`default` in Bitnami's chart), for
`reflowfy analytics init` and for the manager. The tables are then made `ON CLUSTER` and
replicated, which needs ClickHouse Keeper.

Reflowfy keeps the whole history in **one shard**: it does not spread it over the others. So
`CLICKHOUSE_URL` must reach the replicas of one shard only, never an address that picks any
server.

An address that picks any shard makes the numbers in the web console change at every read, because each
shard has only a part of the history. When Reflowfy finds that the address does so, it copies nothing
more (`HistorySplit`), and the manager's log, `reflowfy analytics status` and the console's **System** page
say so. Correct the address within `ANALYTICS_MAX_HOLD_HOURS`, after which Postgres deletes runs that were not
copied. Rows that are already spread over several shards are not merged.
Until the address is corrected, `/retry-failed` can answer `409`: waiting does not help.

If `init` fails with `Database reflowfy does not exist`, `CLICKHOUSE_CLUSTER` is not set and
the address goes to several servers: one of them got the database and another the next statement.
Set both as above and run `init` again.

## How the copy behaves

- **Once per deployment.** With several managers, one copies (a lease in Postgres); the others
  stand by and take over within a minute if it stops. A manager restarted on the same host
  (a container restart, even a killed one) takes the copy back at once.
- **Every row once.** A batch the manager sent but did not see confirmed (it was killed
  mid-insert) is sent again with the same insert token, and ClickHouse keeps it once.
- **The purge waits for it.** A finished run is deleted from Postgres only after it is copied,
  or at most `ANALYTICS_MAX_HOLD_HOURS` later (logged `analytics_history_dropped` and counted, so
  a ClickHouse that is down for days does not fill Postgres).
- **An odd value does not stop it.** A number larger than its ClickHouse column holds is stored as
  the column's limit, and text that is not valid Unicode gets `?` in place of the bad characters.
  The log line `analytics_values_changed` names the columns and how many values, never the values.
- **`/retry-failed` waits for it.** Retrying a failed job overwrites its row in Postgres, so
  before it requeues anything the manager copies the failures it is about to retry (only those
  `error_contains` and `error_type` pick) and waits for that copy. The whole check answers within 7 seconds, well inside the public
  API's 10 s to the manager, even when ClickHouse does not answer at all. A retry right after a
  run ended just works. When they still cannot be copied (ClickHouse is down, or another
  manager holds the sync, or the 7 seconds ran out) the route answers `409` ("History of N failed job(s) is not synced
  yet"): try again once ClickHouse is back, or pass `?force=true` to retry now and leave those
  failures out of history. The public API passes `force` on to the manager.

## Watching it

| Log event | When |
|---|---|
| `analytics_sync_start` / `analytics_disabled` | at the manager's start |
| `analytics_sync_lease` | this manager took (or gave up) the copy |
| `analytics_lease_freed` | a restarted manager took back the copy its previous process held |
| `analytics_synced` | rows copied, per table |
| `analytics_sync_failed` | nothing could be copied: an insert failed, tables are missing, or the address reaches several shards (logged once a minute while it lasts) |
| `analytics_split_unchecked` | the check that `CLICKHOUSE_URL` reaches one shard could not finish; copying goes on. It is a warning when several shards were found before and no check could finish for 30 minutes since |
| `analytics_values_changed` | values were fitted to their columns, by column and count |
| `analytics_batch_resent` | a batch was sent again after a restart |
| `retention_waiting_for_analytics` / `analytics_history_dropped` | the purge kept runs, or deleted runs not copied |
| `analytics_retry_waiting_for_sync` / `analytics_history_skipped` | `/retry-failed` answered 409, or was forced |

Metrics, each labelled `stream` (`executions`, `jobs` — their steps go with them — and `pipeline_starts`; an error before any table is read, such as missing tables, is `schema`, and an address that reaches several shards is `split`):
`reflowfy_analytics_rows_synced_total`, `reflowfy_analytics_sync_errors_total`,
`reflowfy_analytics_sync_lag_seconds` (how old the oldest row not yet copied is; 0 when nothing is waiting. It keeps growing while nothing can be copied, missing tables or ClickHouse refusing included, so alert on it. Only the manager that holds the copy reports it)
and `reflowfy_analytics_rows_dropped_total` (history lost to the hold or a forced retry).
