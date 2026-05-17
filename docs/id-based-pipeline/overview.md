---
sidebar_position: 1
---

# IdBasedPipeline

`IdBasedPipeline` is a specialized pipeline for **per-ID fan-out patterns** — when you need to fetch and process data for a list of individual IDs.

## When to Use

Use `IdBasedPipeline` when:
- You have a list of IDs (user IDs, order IDs, entity keys)
- Each ID requires a separate source query (e.g., `/users/{id}/records`)
- You want Kafka to parallelize processing across thousands of IDs

Use `AbstractPipeline` when you're paginating a single large dataset without per-ID logic.

## How It Works

1. You provide `ids` in `runtime_params`
2. Reflowfy creates one job per ID (or per batch of IDs if `ids_batch_size > 1`)
3. Each job calls `define_source()` with `current_ids` injected into `runtime_params`
4. Workers process each job independently and in parallel

## Defining an IdBasedPipeline

```python
from reflowfy.core.id_based_pipeline import IdBasedPipeline
from reflowfy import paginated_api_source, kafka_destination

class UserRecordsPipeline(IdBasedPipeline):
    name = "user_records"
    rate_limit = 20

    def define_source(self, runtime_params):
        # current_ids is always a list — even in single-ID mode it's [id]
        user_id = runtime_params["current_ids"][0]
        return paginated_api_source(
            base_url="https://api.example.com",
            endpoint=f"/users/{user_id}/records",
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return kafka_destination(
            bootstrap_servers="kafka:9092",
            topic="user-records",
        )
```

## Triggering

Provide `ids` in `runtime_params`:

```bash
curl -X POST http://localhost:8001/run \
  -H "Content-Type: application/json" \
  -d '{
    "pipeline_name": "user_records",
    "runtime_params": {
      "ids": [1001, 1002, 1003, 1004, 1005]
    }
  }'
```

Reflowfy creates 5 jobs — one per ID — dispatched to Kafka in parallel.

## Batch Mode (`ids_batch_size`)

Process multiple IDs per source resolution (useful when your API accepts bulk ID queries):

```python
class BulkSyncPipeline(IdBasedPipeline):
    name = "bulk_sync"
    ids_batch_size = 10  # 10 IDs per source call

    def define_source(self, runtime_params):
        ids = runtime_params["current_ids"]  # list of up to 10
        ids_param = ",".join(str(i) for i in ids)
        return paginated_api_source(
            base_url="https://api.example.com",
            endpoint=f"/items?ids={ids_param}",
            data_key="items",
        )
```

With 100 IDs and `ids_batch_size=10`, Reflowfy creates 10 jobs (10 IDs each).

## Built-in `ids` Parameter

`IdBasedPipeline` automatically includes a required `ids` parameter. You do not need to declare it in `define_parameters()`. It is injected as `current_ids` into every source call.

## See Also

- [Examples](/id-based-pipeline/examples) — full working examples
- [AbstractPipeline](/core-concepts/pipelines) — standard pipeline for large datasets
