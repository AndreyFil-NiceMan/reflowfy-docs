---
sidebar_position: 1
---

# Elasticsearch Source

The `ElasticSource` fetches data from Elasticsearch using the **Scroll API** for reliable pagination over large datasets.

## Import

```python
from reflowfy import elastic_source
# or
from reflowfy.sources.elastic import ElasticSource
```

## Configuration

| Parameter | Type | Default | Description |
|---|---|---|---|
| `url` | `str` | required | Elasticsearch URL |
| `index` | `str` | required | Index pattern to query |
| `base_query` | `dict` | required | Query DSL (supports Jinja2) |
| `scroll` | `str` | `"2m"` | Scroll window duration |
| `size` | `int` | `1000` | Documents per scroll page (= job size) |
| `auth` | `tuple` | `None` | `(username, password)` for basic auth |
| `verify_certs` | `bool` | `True` | Verify SSL certificates |
| `health_check_enabled` | `bool` | `True` | Check connectivity before running |

## Example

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

## With Authentication

```python
elastic_source(
    url="https://my-cluster.elastic.cloud",
    index="users",
    base_query={"query": {"match_all": {}}},
    auth=("elastic", "my-password"),
    verify_certs=True,
)
```

## Runtime Parameter Injection (Jinja2)

Use `{{ param_name }}` in any string value inside `base_query`. Values are resolved from `runtime_params` at execution time:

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

## Reusable Source

```python
# sources/prod_elastic.py
import os
from reflowfy import source, elastic_source

@source("prod_elastic")
def prod_elastic(index, base_query):
    return elastic_source(
        url=os.getenv("ELASTIC_URL", "http://elasticsearch:9200"),
        index=index,
        base_query=base_query,
    )
```

Use it in a pipeline:

```python
from sources.prod_elastic import prod_elastic

def define_source(self, runtime_params):
    return prod_elastic(
        index="orders-*",
        base_query={"query": {"term": {"status": "pending"}}},
    )
```
