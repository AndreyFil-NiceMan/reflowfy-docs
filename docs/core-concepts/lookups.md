---
description: "Read Elasticsearch, SQL, an API or S3 from inside a transformation with source.fetch and source.fetch_async."
sidebar_position: 6
---

# Looking up data in a transformation

A transformation can read any source: look a customer up in Elasticsearch, a price in a SQL table, a file in S3. Build the source as you would in `define_source`, and read it with one of two methods:

| Where you are | Call |
|---|---|
| a `def` step or hook | `source.fetch(runtime_params)` |
| an `async def` step or hook | `await source.fetch_async(runtime_params)` |

Both return the source's list of records, and both work in a transformation and in `define_transformations`. `limit=` caps how many. Every source has them, your own [custom sources](../sources/custom-sources.md) too.

:::note Version
`fetch_async` on every source, `literal`, and what this page says about retries, shared connections and remembered fetches need a Reflowfy newer than 1.1.18.
:::

## One lookup per record

```python
from reflowfy import Record, RuntimeParams, SkipRecord, elastic_source, load_query, secret, transformation


@transformation(per_record=True, concurrency=16)
async def attach_customer(record: Record, runtime_params: RuntimeParams) -> Record:
    source = elastic_source(
        url="http://elasticsearch:9200",
        index="customers",
        base_query=load_query("customer_by_id.json"),
        auth=("reader", secret("ELASTIC_PASSWORD")),
    )
    found = await source.fetch_async({**runtime_params, "customer_id": record["customer_id"]}, limit=1)
    if not found:
        raise SkipRecord("no such customer")
    return {**record, "customer": found[0]["data"]["_source"]}
```

with `src/queries/customer_by_id.json`:

```json
{"query": {"term": {"customer_id": "{{ customer_id }}"}}}
```

The templates in a query are filled from the dict you pass to `fetch`, so add the record's values to it as above.

`load_query` imported from `reflowfy` works in a decorated function, where there is no `self`. It looks in the first `queries/` folder that has the file, starting above the file that calls it.

Do not call `fetch` in an `async def`: it blocks the job's other records while it waits. Reflowfy logs `fetch_blocks_event_loop` once when it sees that.

## One query for the whole job

One request for all the records is much faster than one per record. Use it when the service can take a list of ids:

```python
from reflowfy import Records, RuntimeParams, secret, sql_source, transformation


@transformation
def attach_prices(records: Records, runtime_params: RuntimeParams) -> Records:
    source = sql_source(
        connection_url=secret("SHOP_DB_URL"),
        query="SELECT sku, price FROM prices WHERE sku IN {{ skus }}",
    )
    rows = source.fetch({**runtime_params, "skus": [r["sku"] for r in records]})
    prices = {row["data"]["sku"]: row["data"]["price"] for row in rows}
    return [{**r, "price": prices.get(r["sku"])} for r in records]
```

For Elasticsearch, use a `terms` query built in Python; all matching documents are returned, page by page.

## In `define_transformations`

A fetch in `define_transformations` works the same way. That hook runs again before every step, so its fetch is made once per job and the same rows are returned on later calls:

- The same source with the same parameters is the same fetch. A changed parameter is a new one.
- An empty result is not kept, so a hook can wait for rows to appear.
- A job keeps up to 1 MB. Anything larger is fetched again before every step, and Reflowfy logs `hook_fetch_not_kept`. Fetch it inside a transformation instead.

A fetch inside a transformation is made every time you call it.

## Retries and connections

- **`retry=` on the source is honoured**, as it is for the job's own source: `elastic_source(..., retry=RetryConfig(max_attempts=3))`. See [Retries](../operations/retries.md).
- **Connections are shared within a job.** Sources with the same address, credentials and settings use one client, closed when the job ends, so building the source inside the function costs little. A source object kept at module level keeps its own connection between jobs.
- `fetch_async` runs up to 32 fetches at once per process.

## Values from records are data

Every string in a source's configuration is a template. A value that came from outside must not be one, so Reflowfy never renders the text of runtime parameters, pushed records and fetched rows, even when it holds `{{ }}`:

```python
elastic_source(..., base_query={"query": {"term": {"name": record["name"]}}})  # safe
```

A **new** string you make from such a value is not recognised. Mark it with `literal`, imported from `reflowfy`:

```python
elastic_source(..., base_query={"query": {"wildcard": {"name": literal(f"{record['name']}*")}}})
```

Passing the value as a parameter (`"{{ name }}*"` with `fetch({**runtime_params, "name": record["name"]})`) needs no `literal`. A `sql_source` query is always a template: pass values as `{{ name }}` or `params=`, never inside an f-string. The same applies to your own source's `split()`: wrap what it read in `literal(...)` before it goes into a slice's configuration.

A parameter's **default** is your own text and is still rendered. A value given to a run that holds `{{ }}` is not.

## Large rows

When a lookup turns a small record into a large one, for example an id into a 5 MB document, the job holds all of its records in memory until it sends them. Set a small [`records_per_job`](./pipelines/push-pipeline.md) or `docs_per_job`, and ask only for the fields you need (`_source` in Elasticsearch, a column list in SQL).

## Seeing the lookups

A job that made lookups logs `source_fetches` and stores `source_fetches` in its [stats](../operations/observability.md): calls, records and seconds per source class. The counter is `reflowfy_source_fetches_total`.

To test a step without the service, see [Testing pipelines](../testing/testing-pipelines.md).
