---
sidebar_position: 2
---

# Sources

A source defines **where data comes from**. It is responsible for fetching records and, in distributed mode, splitting work into jobs that Kafka workers consume in parallel.

## Built-in Sources

| Source | Class | Use Case |
|---|---|---|
| Elasticsearch | `ElasticSource` | Scroll-based pagination |
| SQL | `SqlSource` | ID-range or offset pagination |
| REST API (paginated) | `PaginatedAPISource` | Offset, page, cursor, or Link pagination |
| S3 | `S3Source` | Bucket object listing and content reading |

See [Sources Reference](/sources/elasticsearch) for full configuration of each.

## Reusable Sources with `@source`

Pre-configure a source once and reuse it across pipelines:

```python
# sources/prod_elastic.py
import os
from reflowfy import source, elastic_source

@source("prod_elastic")
def prod_elastic(**overrides):
    return elastic_source(
        url=os.getenv("ELASTIC_URL"),
        index="production-logs",
        **overrides
    )
```

Use it inside `define_source()`:

```python
def define_source(self, runtime_params):
    return prod_elastic(base_query={"query": {"match_all": {}}})
```

## Runtime Parameter Injection

Source configs support Jinja2 templates. Values are resolved from `runtime_params` at execution time:

```python
elastic_source(
    url="http://es:9200",
    index="users",
    base_query={
        "query": {
            "term": {"env": "{{ env }}"}  # resolved from runtime_params["env"]
        }
    }
)
```

## Health Checks

Most sources support an optional health check that verifies connectivity before a pipeline runs:

```python
elastic_source(
    url=os.getenv("ELASTIC_URL"),
    index="users",
    health_check_enabled=True,  # default: True
)
```

## Custom Sources

Subclass `BaseSource` and implement three methods:

```python
from reflowfy.sources.base import BaseSource, SourceJob

class MySource(BaseSource):
    def fetch(self, runtime_params, limit=None):
        # Local mode: return a list of records
        return [{"id": 1}, {"id": 2}]

    def split_jobs(self, runtime_params, batch_size=1000):
        # Distributed mode: yield SourceJob instances
        for chunk in self._get_chunks():
            yield SourceJob(data=chunk, metadata={})

    def fetch_jobs(self, runtime_params):
        return self.fetch(runtime_params)
```
