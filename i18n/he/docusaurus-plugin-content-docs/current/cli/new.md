---
sidebar_position: 2
---

# reflowfy new

יצירת שלד לרכיבי Reflowfy חדשים — pipelines, sources, destinations או transformations.

## שימוש

```bash
reflowfy new pipeline NAME
reflowfy new source NAME
reflowfy new destination NAME
reflowfy new transformation NAME
```

## תת-פקודות

| תת-פקודה | יוצר | מיקום |
|---|---|---|
| `pipeline NAME` | מחלקת Pipeline | `pipelines/NAME.py` |
| `source NAME` | פקטורית `@source` | `sources/NAME.py` |
| `destination NAME` | פקטורית `@destination` | `destinations/NAME.py` |
| `transformation NAME` | פקטורית `@transformation` | `transformations/NAME.py` |

## דוגמאות

```bash
# Create a new pipeline
reflowfy new pipeline user_sync
# → creates pipelines/user_sync.py with class UserSyncPipeline

# Create a reusable source
reflowfy new source production_elastic
# → creates sources/production_elastic.py

# Create a reusable destination
reflowfy new destination data_warehouse
# → creates destinations/data_warehouse.py

# Create a transformation
reflowfy new transformation flatten_json
# → creates transformations/flatten_json.py
```

## Pipeline שנוצר

הרצת `reflowfy new pipeline user_sync` יוצרת:

```python
# pipelines/user_sync.py
from reflowfy import AbstractPipeline, PipelineParameter

class UserSyncPipeline(AbstractPipeline):
    """UserSyncPipeline pipeline."""
    name = "user_sync"
    rate_limit = 50

    def define_parameters(self):
        return [
            # PipelineParameter(name="param", required=True, description="..."),
        ]

    def define_source(self, runtime_params):
        # from reflowfy import elastic_source
        # return elastic_source(url="http://elasticsearch:9200", index="my-index")
        pass

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        # from reflowfy import kafka_destination
        # return kafka_destination(bootstrap_servers="kafka:9092", topic="output")
        pass
```
