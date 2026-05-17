---
sidebar_position: 2
---

# IdBasedPipeline Examples

## Example 1: Sync Per-User API Data to Kafka

Fetch records for each user ID from a paginated API and send to Kafka.

```python
import os
from reflowfy.core.id_based_pipeline import IdBasedPipeline
from reflowfy import paginated_api_source, kafka_destination

class UserActivityPipeline(IdBasedPipeline):
    name = "user_activity_sync"
    rate_limit = 10

    def define_source(self, runtime_params):
        user_id = runtime_params["current_ids"][0]
        return paginated_api_source(
            base_url=os.getenv("API_BASE_URL"),
            endpoint=f"/users/{user_id}/activity",
            auth_type="bearer",
            auth_token=os.getenv("API_TOKEN"),
            pagination_type="cursor",
            cursor_param="after",
            cursor_response_key="next_cursor",
            data_key="events",
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return kafka_destination(
            bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS"),
            topic="user-activity",
        )
```

Trigger with 1000 user IDs:

```bash
curl -X POST http://localhost:8001/run \
  -d '{
    "pipeline_name": "user_activity_sync",
    "runtime_params": {"ids": [1, 2, 3, 4, 5]}
  }'
```

Reflowfy creates one parallel job per ID automatically.

## Example 2: Batch Mode — 10 IDs Per Query

```python
from reflowfy.core.id_based_pipeline import IdBasedPipeline
from reflowfy import paginated_api_source, console_destination

class BulkOrderSyncPipeline(IdBasedPipeline):
    name = "bulk_order_sync"
    ids_batch_size = 10  # process 10 order IDs per job

    def define_source(self, runtime_params):
        order_ids = runtime_params["current_ids"]  # list of up to 10
        ids_param = ",".join(str(i) for i in order_ids)
        return paginated_api_source(
            base_url="https://orders-api.example.com",
            endpoint=f"/orders?ids={ids_param}",
            data_key="orders",
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return console_destination()
```

With 100 IDs and `ids_batch_size=10`, Reflowfy creates 10 jobs (10 IDs each).

## Example 3: Local Testing with `reflowfy test`

Test an IdBasedPipeline locally without Kafka:

```bash
reflowfy test user_activity_sync --params '{"ids": [42, 43]}'
```

Results print to console for each ID.
