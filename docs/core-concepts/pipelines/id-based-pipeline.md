---
sidebar_position: 2
---

# IdBasedPipeline

`IdBasedPipeline` is a specialized pipeline for **per-ID patterns** — when you need to fetch and process data for a list of individual IDs.

## When to Use

Use `IdBasedPipeline` when you have a list of known IDs 

## How It Works

1. You provide `ids` in `runtime_params`
2. Reflowfy creates one job per ID (or per batch of IDs if `ids_batch_size > 1`)
3. Each job calls `define_source()` with `current_ids` injected into `runtime_params`
4. Workers process each job independently and in parallel

## Defining an IdBasedPipeline

```python
from reflowfy.core.id_based_pipeline import IdBasedPipeline
from reflowfy import elastic_source, kafka_destination

class UserRecordsPipeline(IdBasedPipeline):
    name = "user_records"
    rate_limit = 20

    def define_source(self, runtime_params):
        # current_ids is always a list — even in single-ID mode it's [id]
        user_id = runtime_params["current_ids"][0]
        return elastic_source(
            url="http://elasticsearch:9200",
            index="user-records-*",
            base_query={
                "query": {"term": {"user_id": user_id}},
                "sort": [{"timestamp": {"order": "asc"}}],
            },
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return kafka_destination(
            bootstrap_servers="kafka:9092",
            topic="user-records",
        )
```

## Batch Mode (`ids_batch_size`)

Process multiple IDs per source query using Elasticsearch's `terms` filter:

```python
class BulkSyncPipeline(IdBasedPipeline):
    name = "bulk_sync"
    ids_batch_size = 10  # 10 IDs per source call

    def define_source(self, runtime_params):
        order_ids = runtime_params["current_ids"]  # list of up to 10
        return elastic_source(
            url="http://elasticsearch:9200",
            index="orders",
            base_query={
                "query": {"terms": {"order_id": order_ids}},
            },
        )
```

With 100 IDs and `ids_batch_size=10`, Reflowfy creates 10 jobs (10 IDs each).

## Built-in `ids` Parameter

`IdBasedPipeline` automatically includes a required `ids` parameter. You do not need to declare it in `define_parameters()`. It is injected as `current_ids` into every source call.

## Examples

### Example 1: Sync Per-User Events to Kafka

Fetch activity events for each user ID from Elasticsearch and send to Kafka.

```python
import os
from reflowfy.core.id_based_pipeline import IdBasedPipeline
from reflowfy import elastic_source, kafka_destination

class UserActivityPipeline(IdBasedPipeline):
    name = "user_activity_sync"
    rate_limit = 10

    def define_source(self, runtime_params):
        user_id = runtime_params["current_ids"][0]
        return elastic_source(
            url=os.getenv("ELASTIC_URL", "http://elasticsearch:9200"),
            index="user-activity-*",
            base_query={
                "query": {"term": {"user_id": user_id}},
                "sort": [{"timestamp": {"order": "asc"}}],
            },
            auth=(os.getenv("ELASTIC_USER"), os.getenv("ELASTIC_PASSWORD")),
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return kafka_destination(
            bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS"),
            topic="user-activity",
        )
```

Reflowfy creates one parallel job per ID automatically.

### Example 2: Batch Mode — 10 IDs Per Query

```python
from reflowfy.core.id_based_pipeline import IdBasedPipeline
from reflowfy import elastic_source, console_destination

class BulkOrderSyncPipeline(IdBasedPipeline):
    name = "bulk_order_sync"
    ids_batch_size = 10  # process 10 order IDs per job

    def define_source(self, runtime_params):
        order_ids = runtime_params["current_ids"]  # list of up to 10
        return elastic_source(
            url="http://elasticsearch:9200",
            index="orders",
            base_query={
                "query": {"terms": {"order_id": order_ids}},
            },
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return console_destination()
```

With 100 IDs and `ids_batch_size=10`, Reflowfy creates 10 jobs (10 IDs each).

## See Also

- [AbstractPipeline](./abstract-pipeline) — standard pipeline for large datasets
- [Execution Modes](/core-concepts/execution-modes) — local vs distributed
