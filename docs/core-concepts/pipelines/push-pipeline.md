---
sidebar_position: 3
---

# PushPipeline

An [`AbstractPipeline`](./abstract-pipeline.md) *pulls* its records from a source it defines. A
`PushPipeline` has them *pushed* in: the caller sends a JSON list, of objects or of
plain values such as strings, and Reflowfy splits it into jobs of `records_per_job` records (default
**100**).

The records can be pushed by:

- an HTTP caller: `{"records": [...]}` in the body of the pipeline's run route;
- another pipeline: `start_pipeline(...)` or `pipeline_destination(...)` (see
  [Chaining pipelines](../../operations/chaining.md));
- `reflowfy test`: `-p 'records=[...]'`.

`PushPipeline` replaced `IdBasedPipeline` (see [Migrating](#migrating-from-idbasedpipeline)).

## The pushed records are the data (default)

Without `define_source`, each job's records are its share of the pushed records, exactly as
pushed. Nothing is fetched: the records go straight to the transformations.

```python
# src/pipelines/enrich_orders.py
from reflowfy import PushPipeline, Records, RuntimeParams, kafka_destination, transformation


@transformation
def add_tax(records: Records, runtime_params: RuntimeParams) -> Records:
    return [{**r, "tax": round(r["amount"] * 0.2, 2)} for r in records]


class EnrichOrders(PushPipeline[RuntimeParams]):
    name = "enrich_orders"
    records_per_job = 100          # 250 pushed records -> 3 jobs (100, 100, 50)

    def define_transformations(self, records: Records, runtime_params: RuntimeParams):
        return [add_tax]

    def define_destination(self, records: Records, runtime_params: RuntimeParams):
        return kafka_destination(bootstrap_servers="kafka:9092", topic="orders-enriched")
```

Run it:

```bash
curl -X POST "http://localhost:8000/pipelines/enrich_orders/run" \
  -H "Content-Type: application/json" \
  -d '{"records": [{"id": 1, "amount": 10}, {"id": 2, "amount": 25}]}'
```

The pushed records are passed as they are: they are **not** wrapped as `{"data": ...}` the way a
built-in source wraps what it fetches. Every hook of the job also finds the job's share, as pushed,
in `runtime_params["pushed_records"]`, a copy that stays unchanged while the steps change the
records.

A record can also be a plain value: `{"records": ["29282", "34455"]}` gives the hooks the strings
themselves. What reads a field needs objects: a `{field}` placeholder in a destination and a
`dedup_key` that names a field both fail on a string. A per-record transformation can be given a
string, but it must return an object.

## The pushed records are keys

Implement `define_source` and the pushed records become keys (IDs, lookups) that each job fetches
with. It gets the job's records, like the other hooks, and returns a source (or a list of records,
used as they are). Take from each record what the source needs:

```python
# src/pipelines/user_sync.py
from reflowfy import PushPipeline, RuntimeParams, console_destination, id_based_api_source


class UserSync(PushPipeline[RuntimeParams]):
    name = "user_sync"
    records_per_job = 10           # 10 IDs per job

    def define_source(self, records, runtime_params: RuntimeParams):
        return id_based_api_source(
            base_url="https://api.example.com",
            endpoint_template="/users/{id}",          # one request per ID
            ids=[r["id"] for r in records],
        )

    def define_transformations(self, records, runtime_params: RuntimeParams):
        return []

    def define_destination(self, records, runtime_params: RuntimeParams):
        return console_destination()
```

```bash
curl -X POST "http://localhost:8000/pipelines/user_sync/run" \
  -H "Content-Type: application/json" \
  -d '{"records": [{"id": 101}, {"id": 102}, {"id": 103}]}'
```

:::note Version
`define_source(self, records, runtime_params)` needs a Reflowfy newer than 1.2.0. Up to 1.2.0 it was
`define_source(self, runtime_params)`, with the records in `runtime_params["pushed_records"]`. That
form still runs, but a type checker reports it. Only a `PushPipeline` gets `records` here: an
`AbstractPipeline` has none yet when its `define_source` is called.
:::

- `define_source` is called **once per job**, with that job's share of the pushed records.
- `records` holds what was pushed, unchanged: `{"records": [101, 102]}` gives plain numbers, so
  pass them on as they are.
- A record without the field you read (a `KeyError`) fails the run while it is planned. To refuse it
  before the run starts, check `runtime_params["records"]` in `validate_parameters`.
- A key that `define_source` writes into `runtime_params` stays with that job.

The same pattern works with any source, such as an Elasticsearch `terms` query over the job's IDs.

### One source per record

Set `records_per_job = 1`: `define_source` is then called once for each pushed record, with a list
of one, and each record is a job of its own. That is also one query per record, so prefer a query
that takes many IDs when there are many records.

### Records from another pipeline

A pipeline that sends to this one with
[`pipeline_destination`](../../operations/chaining.md#pipeline_destination-the-jobs-records-become-a-childs-input)
pushes its records **whole**. Those of a built-in source are `{"data": {...}}`, so the ID is one
level down:

```python
from reflowfy import PushPipeline, RuntimeParams, console_destination, elastic_source


class CustomerSync(PushPipeline[RuntimeParams]):
    name = "customer_sync"

    def define_source(self, records, runtime_params: RuntimeParams):
        ids = [r["data"]["customer_id"] for r in records]
        return elastic_source(
            url="http://elasticsearch:9200",
            index="customers",
            base_query={"query": {"terms": {"id": ids}}},
        )

    def define_transformations(self, records, runtime_params: RuntimeParams):
        return []

    def define_destination(self, records, runtime_params: RuntimeParams):
        return console_destination()
```

Don't pass the records themselves where a source takes ids. `elastic_source` (in a `terms` query)
and `id_based_api_source` refuse a whole record there and name the fix. Up to 1.2.0 they accepted
it: Elasticsearch read every key and value of the record as an id and could return other documents,
and the API answered 404 for each, which is skipped.

To keep the pushed record and add what you looked up, such as one Elasticsearch document per pushed
ID, leave `define_source` out and look it up in a transformation:
[One lookup per record](../lookups.md#one-lookup-per-record).

## Owning the split: `define_jobs`

Override `define_jobs` to plan the jobs yourself. It is the only hook that sees the caller's whole
list, in `runtime_params["records"]`. Return or `yield` jobs as for an
[`AbstractPipeline`](./abstract-pipeline.md#building-the-jobs-yourself-define_jobs): lists of
records, sources, or `job(records, **params)`.

```python
from typing_extensions import Annotated

from reflowfy import Param, PushPipeline, RuntimeParams, console_destination, job


class ChildParams(RuntimeParams, total=False):
    parent_id: Annotated[int, Param(internal=True)]


class ChildSync(PushPipeline[ChildParams]):
    name = "child_sync"

    def define_jobs(self, runtime_params: ChildParams):
        for parent in runtime_params.get("records", []):
            child_ids = fetch_child_ids(parent["id"])          # your own code
            yield job([{"child_id": c} for c in child_ids], parent_id=parent["id"])

    def define_transformations(self, records, runtime_params: ChildParams):
        return []

    def define_destination(self, records, runtime_params: ChildParams):
        return console_destination()
```

With `define_jobs` overridden, `define_source` is optional, and `pushed_records`
is set only if you attach it yourself with `job(...)`.

## The `records` parameter

- `records` is built in: it is required, must be a non-empty list, and appears in the run route's
  JSON body and in Swagger. Do not declare it in `define_parameters()` or your params type (that
  raises an error).
- Add your own parameters as usual; scalar ones are query parameters of the run route, list and
  dict ones go in the JSON body next to `records`.
- No job receives the whole `records` list: only `define_jobs` reads it. Each job sees its share
  in `pushed_records`.

## Hooks and attributes

| | Required | Notes |
|---|---|---|
| `records_per_job` | no | Pushed records per job. Default `100`. |
| `define_source(records, params)` | no | Implement it to fetch with the pushed records. Called once per job, with its share. |
| `define_jobs(params)` | no | Override to plan the jobs from `params["records"]` yourself. |
| `define_transformations(records, params)` | yes | Return `[]` for none. |
| `define_destination(records, params)` | yes | As for `AbstractPipeline`. |

Everything else (`rate_limit`, `schedules`, `job_retry`, deduplication, `record_type`, lifecycle
hooks) works as on [`AbstractPipeline`](./abstract-pipeline.md).

## Testing and scaffolding

```bash
reflowfy new pipeline enrich_orders --push           # scaffold a PushPipeline and its test
reflowfy test enrich_orders -p 'records=[{"id": 1, "amount": 10}]'
```

`reflowfy test` plans the pushed records like the manager does and reports each job
(`Job 1/3: 100 record(s)`). In a pytest, `run_pipeline("enrich_orders", records=[...])` from
`reflowfy.testing` does the same. See [Testing pipelines](../../testing/testing-pipelines.md).

## Migrating from IdBasedPipeline

`IdBasedPipeline` was removed with no alias. To migrate:

| IdBasedPipeline | PushPipeline |
|---|---|
| `from reflowfy.core.id_based_pipeline import IdBasedPipeline` | `from reflowfy import PushPipeline` |
| `ids` parameter in the request | `records` parameter |
| `runtime_params["current_ids"]` | `runtime_params.get("pushed_records", [])` |
| `runtime_params["current_id"]` | removed: use `pushed_records[0]` with `records_per_job = 1` |
| `ids_batch_size` (default 1) | `records_per_job` (default **100**) |

The defaults differ: an `IdBasedPipeline` made one job per ID, a `PushPipeline` makes one job per
100 records. Set `records_per_job = 1` to keep one job per ID. A pipeline that used
`define_source` with `current_ids` becomes a `PushPipeline` whose `define_source` reads
`records`.

## See also

- [AbstractPipeline](./abstract-pipeline.md): the pull-based pipeline and every shared attribute
- [Pipeline Parameters](./pipeline-parameters.md): adding your own parameters
- [Chaining pipelines](../../operations/chaining.md): pushing records from one pipeline to another
