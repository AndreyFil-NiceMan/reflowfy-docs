---
sidebar_position: 3
---

# PushPipeline

An [`AbstractPipeline`](./abstract-pipeline.md) *pulls* its records from a source it defines. A
`PushPipeline` has them *pushed* in: the caller sends a list of JSON objects, and Reflowfy splits
it into jobs of `records_per_job` records (default **100**).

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

The pushed objects are passed as they are: they are **not** wrapped as `{"data": ...}` the way a
built-in source wraps what it fetches. Every hook of the job also finds the job's share, as pushed,
in `runtime_params["pushed_records"]`, a copy that stays unchanged while the steps change the
records.

## The pushed records are keys

Implement `define_source` and the pushed records become keys (IDs, lookups) that each job fetches
with. `define_source` is called **once per job** and returns a source (or a list of records, used
as they are). Name the field that holds a record's key with `record_key`, and read the job's keys
from `runtime_params["pushed_keys"]`:

```python
# src/pipelines/user_sync.py
from reflowfy import PushPipeline, RuntimeParams, console_destination, id_based_api_source


class UserSync(PushPipeline[RuntimeParams]):
    name = "user_sync"
    records_per_job = 10           # 10 IDs per job
    record_key = "id"              # the field that holds the ID

    def define_source(self, runtime_params: RuntimeParams):
        return id_based_api_source(
            base_url="https://api.example.com",
            endpoint_template="/users/{id}",          # one request per ID
            ids=runtime_params.get("pushed_keys", []),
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
`record_key` and `pushed_keys` need a Reflowfy newer than 1.2.0. Before, take the keys out of
`runtime_params["pushed_records"]` yourself: `[r["id"] for r in runtime_params.get("pushed_records", [])]`.
:::

- `record_key` can be dotted for a nested field. Records sent by
  [another pipeline](#records-from-another-pipeline) need `"data.id"`.
- A pushed plain value is its own key, so `{"records": [101, 102, 103]}` works too.
- A record without that field, or with an object, a list or `null` in it, is refused before the run
  starts: `/run` rejects the request, and `start_pipeline` or `pipeline_destination` fails the job
  that sends it. The message says which record.
- The whole records of the job stay in `runtime_params["pushed_records"]`.

Read the keys with `runtime_params.get("pushed_keys", [])`: the key is optional on the params
type, so subscripting it fails the type check. A key that `define_source` writes into
`runtime_params` stays with that job.

The same pattern works with any source: an Elasticsearch `terms` query over the job's keys, a SQL
`WHERE id IN {{ pushed_keys }}`, and so on.

### Records from another pipeline

A pipeline that sends to this one with
[`pipeline_destination`](../../operations/chaining.md#pipeline_destination-the-jobs-records-become-a-childs-input)
pushes its records **whole**. Those of a built-in source are `{"data": {...}}`, so the key is one
level down:

```python
from reflowfy import PushPipeline, RuntimeParams, console_destination, elastic_source


class CustomerSync(PushPipeline[RuntimeParams]):
    name = "customer_sync"
    record_key = "data.customer_id"

    def define_source(self, runtime_params: RuntimeParams):
        return elastic_source(
            url="http://elasticsearch:9200",
            index="customers",
            base_query={"query": {"terms": {"id": runtime_params.get("pushed_keys", [])}}},
        )

    def define_transformations(self, records, runtime_params: RuntimeParams):
        return []

    def define_destination(self, records, runtime_params: RuntimeParams):
        return console_destination()
```

Don't pass `pushed_records` itself where a source takes ids. `elastic_source` (in a `terms` query)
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

With `define_jobs` overridden, `define_source` is optional, and `pushed_records` and `pushed_keys`
are set only if you attach them yourself with `job(...)`.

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
| `record_key` | no | With `define_source`: the field, dotted if nested, that holds a pushed record's key. Fills `pushed_keys`. |
| `define_source(params)` | no | Implement it to treat the pushed records as keys. Called once per job. |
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
`define_source` with `current_ids` becomes a `PushPipeline` with a `record_key` and `define_source`
reading `pushed_keys`.

## See also

- [AbstractPipeline](./abstract-pipeline.md): the pull-based pipeline and every shared attribute
- [Pipeline Parameters](./pipeline-parameters.md): adding your own parameters
- [Chaining pipelines](../../operations/chaining.md): pushing records from one pipeline to another
