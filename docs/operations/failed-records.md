---
sidebar_position: 3
description: "Name the record in an error, send a job's good records when some fail, and run only the failed ones again."
---

# Failed records

When a per-record step fails on one record, the whole job fails by default: its other records are not
sent, and a retry runs all of them again. Two settings change that. `record_key` puts the record's own
ID in the error, and `on_error="keep"` sends the good records and keeps only the failed ones, to be run
again on their own.

```python
from reflowfy import AbstractPipeline, Record, RuntimeParams, transformation


@transformation(per_record=True, timeout=10, on_error="keep")
async def look_up_customer(record: Record, runtime_params: RuntimeParams) -> Record:
    customer = await fetch_customer(record["data"]["customer_id"])   # your own lookup
    return {**record, "customer": customer}


class Orders(AbstractPipeline[RuntimeParams]):
    name = "orders"
    record_key = "order_id"

    def define_transformations(self, records, runtime_params):
        return [look_up_customer]
```

If the lookup of order 123 times out, the job sends its other records and logs:

```text
Transformation 'look_up_customer' failed: record 23 (order_id 123): TimeoutError: timed out after 10s; the job goes on without it
```

## Name the record: `record_key`

`record_key` is the field that identifies a record. Its value then stands beside the record's position
in a transformation's error, the log line and the web console. It works with every `on_error`, and
nothing else changes.

- `record_key = "order_id"` is looked up at the top of the record, then under `data`, where a source
  puts what it fetched. For a deeper field use dots: `"customer.id"`.
- The value must be text or a number. A record without one is named by its position only.
- A **batch** step works on all records at once, so its error names one only when it is clear which
  record caused it: one that lacks a key.
- The value is written to the logs and the database (the password in a URL is masked). Choose an ID,
  not an email address or a name.

It also shows in the `record_key` field of the `job_failed` and `record_failed` log lines, so you can
search for one order.

## Keep the failed records: `on_error="keep"`

| `on_error` | A record whose call raised or timed out |
|---|---|
| `"fail"` (default) | fails the job |
| `"skip"` | is dropped and counted: it is gone |
| `"keep"` | is set aside, to be run again: the job sends the others |

The step's own [`retry`](./retries.md#step-retries-retryconfig) comes first: a record is set aside after its last
attempt. The run ends `completed`, and says how many records failed.

What is kept is the record **as the source gave it**, so running it again runs every step on it. If an
earlier step turned it into several records, all of them are held back, and so are the
[pipelines](./chaining.md) it asked to start.

If this step or a later one drops the job with [`SkipJob`](../core-concepts/skipping.md), its failed records are
still set aside.

Use `"keep"` for errors that belong to single records. When a service is down, every record fails, and
then the job fails too, as with `"fail"`.

### When the job fails anyway

The job fails with the record's error, and the reason, when:

- **all** its records failed, or more than 100 of them;
- its failed records take more than 1 MiB, or the run already keeps 10,000 failed records or 100 MiB;
- the failed records of **all runs together** already take `FAILED_RECORDS_MAX_MB` (1024, so 1 GiB);
- the failed record is not valid JSON;
- a **batch** step before this one returned new records, changed them, or wrote to `runtime_params`. It
  may have added records up, so Reflowfy cannot know which fetched records the failed one is made of;
- `define_transformations` adds the step only after another one ran. List it from the start.

A batch step before this one that only filters or sorts is fine, and so is any batch step after it. When
a batch step is in the way, put the step that can fail before it, or make the batch step a
[per-record](../core-concepts/per-record-and-async.md) one. A step that adds records up then does so
without the failed ones: see [the note below](#run-them-again).

A job sent in slices under a [record rate limit](./executions.md#rate-limits) counts all its slices. It
may have sent some of its records by the time it fails.

These limits keep the database small: only failed records are stored in it. Their contents are deleted
when the run ends after a retry that went well, and the rest with their run.

Set `FAILED_RECORDS_MAX_MB` on the workers (in `local` mode, on the manager) to change the limit for all
runs; `0` is no limit. A worker with a value that is negative or not a number does not start.

The limit counts the contents of the records. On disk PostgreSQL needs more: each record's error is
stored too, and while records run again they are there twice. Jobs that end at the same moment can also
pass it a little, by up to 1 MiB each.

Running failed records again is not held to this limit, so it works at a full limit too. A record that
fails again is stored a second time: the first copy goes when the run ends, if the rest of its retry
went well, and otherwise with the run. To make room, run the waiting records again, or keep runs for less time with
[`FAILED_EXECUTION_RETENTION_HOURS`](../getting-started/configuration.md).

`on_error="keep"` is for transformations. A [per-record destination](../destinations/per-record-destinations.md)
takes `"fail"` or `"skip"`. [`job_retry`](./retries.md#job-retries-job_retry) retries failed jobs, not
records that were set aside.

## Run them again

In the [web console](./web-console.md), open the run and select **Retry failed records**. The **Errors**
tab lists each record with its error.

Or use the API:

```bash
curl http://localhost:8001/executions/$ID/failed-records
curl -X POST http://localhost:8001/executions/$ID/retry-failed-records
# {"execution_id": "...", "requeued": 4, "left": 0}
```

| Route | Service | What it does |
|---|---|---|
| `GET /executions/{id}/failed-records?limit=&offset=` | API, Manager | The failed records, those still waiting first: `record_key`, `position`, `transformation`, `error_type`, `error_message`, `job_id`, and, once one is retried, `retry_job_id` and `retry_state`: the job that runs it again and that job's state. Never the contents. 100 by default, at most 1000. |
| `POST /executions/{id}/retry-failed-records` | API, Manager | Runs them again, through every step, in new jobs of the same run, which opens again. At most 1000 a call; `left` says how many still wait. `409` while the run is paused or still planning, or when every waiting record failed again in a retry that has not sent anything yet. If the run ended before that retry did (its worker died, say), the run opens again with this answer, so that the retry can finish: five minutes after the worker was last heard from, by default. |

A record that fails again is set aside again. If it was the only one in its job, that job fails, and
**Retry failed jobs** runs it.

The records that were sent the first time do not run again.

If you cancel the run (or it fails) before a retry sent any of its records, they wait again, and you can
retry them later. If the retry had sent some of its records when the run ended, the rest are not sent,
as with any cancelled job.

Under a record rate limit, a retry can fail before it sends anything, with some of its records set aside
again. Those cannot be run by themselves yet: select **Retry failed jobs** first, which runs that retry.
They stay with it until it has sent some, or until you cancel the run while it is still queued.

:::note Steps that compare records
When failed records run again, `define_transformations` and the batch steps see only them: a total or a
ranking, wherever it is made or kept, is of those records. So don't combine `"keep"` with a total that
takes the place of the records it is made of: when that one fails, the others are not run again. In
the first run, the steps after the one that failed do not see them. A batch step or `define_destination`
that calls `start_pipeline` calls it again, for the failed records.

In a [push pipeline](../core-concepts/pipelines/push-pipeline.md) with `define_source`,
`runtime_params["pushed_records"]` is still the job's whole share, also for the records that were sent
the first time. So don't use `"keep"` in a pipeline where a step acts on a pushed value without a
record, for example by marking it deleted: it would do so for the records that were sent.
:::

## Before you use it

Upgrade the ReflowManager and the workers first. An older worker does not know `on_error="keep"` and
cannot load the pipeline. If your pipeline already has an attribute called `record_key`, it must now
be the name of a field, or be renamed.

## Where they show

| Where | What |
|---|---|
| Logs | a `record_failed` warning for each record (`record_key`, `record_index`, `transformation`, `error_type`); `failed_records_requeued` when they are retried; `failed_records_held` when they failed again in a retry that has not sent anything yet and are left to it; `failed_records_returned` when that retry was cancelled and they wait again; `failed_records_deleted` when the contents of those that went well are deleted (`failed_records_not_deleted` when that failed) |
| `/executions/{id}/stats` | `records_failed`: how many wait to be run again. `records_in` leaves them out until they are |
| Job `stats` | `records_failed`, for the job and for each step |
| Metrics | `reflowfy_records_failed_total{pipeline, transformation}` |
| [`on_execution_complete`](./chaining.md#lifecycle-hooks) | `summary.records_failed` |
| `reflowfy test` (it does not check the size limits) | the failed records under their step, and their number in the last line; `--json` has `records_failed` and `failed_records` |
| [Tests](../testing/testing-pipelines.md) | `failed_records`, of `run_pipeline` and of `apply_transformation` |

A run with failed records waiting is kept for `FAILED_EXECUTION_RETENTION_HOURS` (168), like one with
failed jobs. The [run history](./history.md) in ClickHouse does not hold them.
