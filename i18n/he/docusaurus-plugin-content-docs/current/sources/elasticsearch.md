---
sidebar_position: 1
---

# מקור Elasticsearch

`ElasticSource` שולף נתונים מ-Elasticsearch באמצעות **Scroll API** לצורך דפדוף אמין על מערכי נתונים גדולים.

## ייבוא

```python
from reflowfy import elastic_source
# or
from reflowfy.sources.elastic import ElasticSource
```

## תצורה

| פרמטר | סוג | ברירת מחדל | תיאור |
|---|---|---|---|
| `url` | `str` | required | כתובת Elasticsearch |
| `index` | `str` | required | תבנית אינדקס לשאילתה |
| `base_query` | `dict` | required | Query DSL (תומך ב-Jinja2) |
| `scroll` | `str` | `"2m"` | משך חלון ה-Scroll |
| `size` | `int` | `1000` | מסמכים לדף Scroll (= גודל משימה) |
| `auth` | `tuple` | `None` | `(username, password)` לאימות בסיסי |
| `verify_certs` | `bool` | `True` | אימות תעודות SSL |
| `health_check_enabled` | `bool` | `True` | בדיקת קישוריות לפני הרצה |

## דוגמה

```python
from reflowfy import AbstractPipeline, elastic_source, console_destination

class LogsPipeline(AbstractPipeline):
    name = "logs_pipeline"

    def define_source(self, runtime_params):
        return elastic_source(
            url="http://elasticsearch:9200",
            index="app-logs-*",
            base_query={
                "query": {
                    "range": {
                        "timestamp": {
                            "gte": "now-1d/d",
                            "lt": "now/d"
                        }
                    }
                },
                "sort": [{"timestamp": {"order": "asc"}}]
            },
            size=500,
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return console_destination()
```

## עם אימות

```python
elastic_source(
    url="https://my-cluster.elastic.cloud",
    index="users",
    base_query={"query": {"match_all": {}}},
    auth=("elastic", "my-password"),
    verify_certs=True,
)
```

## הזרקת פרמטרים בזמן ריצה (Jinja2)

השתמש ב-`{{ param_name }}` בכל ערך מחרוזת בתוך `base_query`. הערכים נפתרים מתוך `runtime_params` בזמן הביצוע:

```python
from reflowfy import AbstractPipeline, elastic_source, PipelineParameter

class FilteredLogsPipeline(AbstractPipeline):
    name = "filtered_logs"

    def define_parameters(self):
        return [
            PipelineParameter(name="env", required=True, choices=["dev", "prod"]),
            PipelineParameter(name="level", default="ERROR"),
        ]

    def define_source(self, runtime_params):
        return elastic_source(
            url="http://elasticsearch:9200",
            index="logs-{{ env }}",
            base_query={
                "query": {
                    "bool": {
                        "must": [
                            {"term": {"level": "{{ level }}"}},
                            {"term": {"env": "{{ env }}"}}
                        ]
                    }
                }
            },
        )
```

הפעל עם:

```bash
curl -X POST http://localhost:8001/run \
  -d '{"pipeline_name": "filtered_logs", "runtime_params": {"env": "prod", "level": "WARN"}}'
```

## מקור לשימוש חוזר

```python
# sources/prod_elastic.py
import os
from reflowfy import source, elastic_source

@source("prod_elastic")
def prod_elastic(**overrides):
    return elastic_source(
        url=os.getenv("ELASTIC_URL", "http://elasticsearch:9200"),
        index="production-*",
        **overrides,
    )
```
