---
sidebar_position: 2
---

# דוגמאות IdBasedPipeline

## דוגמה 1: סנכרון נתוני API לפי משתמש ל-Kafka

אחזור רשומות עבור כל מזהה משתמש מ-API עם עימוד ושליחה ל-Kafka.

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

הפעלה עם 1000 מזהי משתמש:

```bash
curl -X POST http://localhost:8001/run \
  -d '{
    "pipeline_name": "user_activity_sync",
    "runtime_params": {"ids": [1, 2, 3, 4, 5]}
  }'
```

Reflowfy יוצר עבודה מקבילית אחת לכל מזהה באופן אוטומטי.

## דוגמה 2: מצב אצווה — 10 מזהים לכל שאילתה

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

עם 100 מזהים ו-`ids_batch_size=10`, Reflowfy יוצר 10 עבודות (10 מזהים כל אחת).

## דוגמה 3: בדיקה מקומית עם `reflowfy test`

בדיקת IdBasedPipeline מקומית ללא Kafka:

```bash
reflowfy test user_activity_sync --params '{"ids": [42, 43]}'
```

התוצאות מודפסות לקונסולה עבור כל מזהה.
