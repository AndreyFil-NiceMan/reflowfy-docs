---
sidebar_position: 3
---

# Content Deduplication

By default every record a job produces is sent to its destination, even if the same record was already sent by an earlier job or an earlier run. Set `enable_duplicate_records = False` and each record is sent **at most once per destination**: a record another job already sent is dropped right before the send.

Deduplication happens on the worker, per record, and works **across executions**: re-running a pipeline over the same data sends nothing new.

| Value | Behavior |
|-------|----------|
| `True` *(default)* | Every record is sent, every time. |
| `False` | A record already sent to the same destination by any job is dropped. |

## Turning it on

```python
from reflowfy import AbstractPipeline, RuntimeParams


class LoadUsers(AbstractPipeline[RuntimeParams]):
    name = "load_users"
    enable_duplicate_records = False
```

It is also an `__init__` keyword argument, and one run can override it through the manager's run request:

```bash
curl -X POST http://localhost:8001/run \
  -H "Content-Type: application/json" \
  -d '{"pipeline_name": "load_users", "enable_duplicate_records": true}'
```

## How it works

After the transformations and right before the send, the worker hashes every record it is about to write. The hash covers:

- the pipeline name;
- the record's identity: the whole record **as sent** (after transformations), or the `dedup_key` you declare;
- the destination's identity: its class, its config and the **account** it writes as ([below](#which-account));
- the params the plan attached to the job with `job(records, **params)`.

The worker claims those hashes in PostgreSQL in bulk, before it sends. Records another job already sent are dropped; the rest are sent.

| Outcome | Job state | Job stats |
|---------|-----------|-----------|
| All records new | `completed` | |
| Some records new | `completed` | `records_deduplicated: N` |
| No record new | `deduplicated` | `records_deduplicated: N` |

Details worth knowing:

- A claim held by the **same** job counts as won: a job re-run after its worker died is not a duplicate of itself.
- A job that fails keeps the claims of the records its destination had already acknowledged and
  releases the rest, so its retry sends only what was not delivered. A retry with nothing left to
  send ends `completed`. A custom destination that does not say what it wrote is sent everything again.
- A job that meets records another **running** job has claimed waits for that job to end ([below](#overlapping-runs)).
- A job whose transformations dropped every record is not a duplicate; it simply sends nothing.
- When records were dropped, `define_destination` is called again with only the records that remain, so a destination built from the records (an `api_destination` body, for example) matches what is sent. A [per-record destination or a `fan_out`](../destinations/per-record-destinations.md) is not re-resolved; each record is deduplicated against each of its own destinations, so one record sent to two topics is two independent writes.

### Which account

The same address with another account is another destination: tenant B's records are sent even if tenant A sent the same ones. The account is told by:

- the user name, where the config has one (basic auth, Kafka's `sasl_username`). A changed password is the same account;
- the variable's name for a [`secret("API_TOKEN")`](../getting-started/configuration.md). A changed value is the same account;
- otherwise the credential itself, as a hash. A **literal** token that you rotate therefore looks like a new account, and records sent within the retention window are sent once more. Use `secret()` or `dedup_identity=` to avoid it. A token fetched anew for every run changes every time, so duplicate protection does nothing until you set one of them. The worker logs `dedup_literal_credential` once for such a destination.

In a destination class of your own, a credential that is an object without a text form (a token provider) cannot be compared. Every account behind it then counts as the same one, and the worker logs `dedup_account_unknown`. Set `dedup_identity=` to tell them apart.

:::note Upgrading
Versions up to 1.2.0 left credentials out, so the same records for a second account at the same address were dropped. After the upgrade, a destination with a literal token or API key can send the records of the last 24 hours (`CONTENT_DEDUP_RETENTION_HOURS`) once more. While old and new workers run side by side, they do not recognise each other's records for such a destination.
:::

## Overlapping runs

A claim says that a job is *about to* send a record, and that job may still fail. So when a job finds some of its records claimed by a job that is still running, it waits:

1. It sends nothing, claims nothing, and goes back to the queue. Its worker is free for other jobs.
2. It runs again after about 1 second, then 2, 4 and so on, up to 30 seconds between tries. Each try fetches and transforms the job's records again.
3. When the other job completed, the records it sent are dropped here. When it failed, this job sends them.

A run can therefore take as long as the run it overlaps. The wait does not count as a failure or a retry: it uses none of `job_retry`'s retries or `JOB_MAX_ATTEMPTS`. While it waits, the job is `pending` and is counted in `jobs_retry_scheduled`.

Claims left behind by a worker that died do not block anybody: once its job is no longer running, the next job that has those records takes the claims over. If the dead worker had already sent some of them, those are sent again.

:::note Upgrading
In versions up to 1.1.18 the overlapping job dropped the claimed records and finished without waiting. If the first job then failed, those records were not sent until a later run carried them or the failed job was retried. During a rolling upgrade, workers that still run the old version keep doing that.

Those versions also do not record what a rate-limited job [parked between slices](./executions.md#long-jobs-park-between-slices) has already sent. Let such runs finish before you upgrade, or an overlapping run can send those records again.
:::

## `dedup_key`: what identifies a record

Because the hash covers the record as sent, a transformation that stamps `processed_at` makes every record new work. Name what identifies a record instead.

A field of the record:

```python
class OrdersById(AbstractPipeline[RuntimeParams]):
    name = "orders_by_id"
    enable_duplicate_records = False
    dedup_key = "order_id"
```

A callable `(record, runtime_params)`, wrapped in `staticmethod` in the class body. Use the params when part of the identity lives only there:

```python
class TenantParams(RuntimeParams, total=False):
    tenant: str


class OrdersPerTenant(AbstractPipeline[TenantParams]):
    name = "orders_per_tenant"
    enable_duplicate_records = False
    dedup_key = staticmethod(lambda record, params: (params.get("tenant"), record["order_id"]))
```

Rules:

- `dedup_key = "order_id"` reads the record's own `order_id`. When it has none, the field is read under `data`, where a built-in source puts what it fetched (`{"data": {...}}`). A dotted path works too: `dedup_key = "customer.id"`.
- A null (`None`) identifies nothing, wherever it is: in the record's own field, under `data`, at a dotted path, or returned by your function. Such records are **all sent, without duplicate protection**: another job or run sends them again. Only a retry of the same job leaves out those its destination had acknowledged, as long as they come out of the transformations unchanged. To protect them, fill the field in a transformation or return something else from a key function; a tuple that holds a null is a value.
- An empty text is a value like any other: all records with one are taken as the same record, and only the first is sent.
- A record missing the key field **fails the job** (`KeyError`) rather than being sent unchecked. [`reflowfy test`](../cli/test.md) and [`run_pipeline`](../testing/testing-pipelines.md) fail on it too, so you see it before you deploy.
- A key that leaves a field out means a change to that field is **not** re-sent until the claim expires.
- `dedup_key` with `enable_duplicate_records = True` raises when the pipeline is constructed.

## Traps

- **Per-job params count.** Jobs tagged differently (`job(rows, slice="a")` vs `job(rows, slice="b")`) never deduplicate against each other. A `PushPipeline`'s `pushed_records`/`records` are left out of the hash.
- **An `api_destination` whose body carries the records.** In the default one-request-per-job mode the body is part of the destination's config, so every hash changes with the batch. Give it `dedup_identity=` (any JSON value naming the real target), or use `per_record=True`:

  ```python
  def define_destination(self, records, runtime_params):
      return api_destination(
          url="https://crm.example.com/bulk",
          body={"items": [r["data"] for r in records]},
          dedup_identity="crm-bulk",
      )
  ```

- **Retries re-send without it.** A retried job (`job_retry` or `/retry-failed`) runs from the start. With dedup off, records it had already written are written again.

## Retention

Claims are kept for `CONTENT_DEDUP_RETENTION_HOURS` (default `24`), then purged by a sweeper on the manager in chunks of `CONTENT_DEDUP_PURGE_CHUNK_SIZE` rows (default `10000`) per transaction, every `CONTENT_DEDUP_SWEEP_INTERVAL_SECONDS` (default `3600`). After a claim expires the same record is sent again: deduplication means "not twice within the retention window", not "never". For a longer window raise `CONTENT_DEDUP_RETENTION_HOURS` (set it on the manager, which purges; it is the same for every pipeline). For "never", make the destination idempotent as well (a Kafka key plus a compacted topic, an upsert by id). Plan for about 0.6 to 0.7 GB of PostgreSQL storage per 4 million records sent within the retention window.

## Observability

- Log: `dedup_sent_kept` when a failed job had already delivered some of its records.
- Log: `Job <id>: N of M records already processed — dropped` (event `records_deduplicated`), or `job_deduplicated` when nothing was new.
- Log: `dedup_waiting` when a job waits for another one, with that job's id in `held_by`.
- Log: `records_unprotected` with how many records had a null `dedup_key`. `reflowfy test` shows it too.
- Job stats: `records_deduplicated`, `dedup_waits` (how often the job waited), and `records_unprotected` (records sent with a null `dedup_key`).
- Metrics: `reflowfy_records_deduplicated_total{pipeline}`; a fully deduplicated job counts as `reflowfy_jobs_processed_total{status="deduplicated"}`, and each wait as `status="dedup_waiting"`.
- Run stats: `deduplicated_jobs` in `/executions/{id}/stats`.

## Not to be confused with

Within one execution a job is never run twice, whatever this setting says: the worker claims a job before running it, and a redelivered Kafka message for a job already claimed is skipped (counted as `redelivered`). See [Executions](./executions.md#worker-claims-and-redelivery). Content deduplication is about the **same records** produced by **different jobs**, in the same run or another one.
