---
sidebar_position: 2
---

# HTTP API Destination (Webhooks)

The `ApiDestination` sends records to HTTP endpoints. Supports individual or batched requests, authentication, custom headers, retry, and optional health checks.

## Import

```python
from reflowfy import api_destination
```

## Configuration

| Parameter | Type | Default | Description |
|---|---|---|---|
| `url` | `str` | required | Target URL |
| `method` | `str` | `"POST"` | HTTP method (`POST`, `PUT`, `PATCH`) |
| `headers` | `dict` | `{}` | Custom HTTP headers |
| `auth_type` | `str` | `None` | `bearer`, `apikey`, or `basic` |
| `auth_token` | `str` | `None` | Token or credentials |
| `timeout` | `float` | `30.0` | Request timeout in seconds |
| `batch_requests` | `bool` | `False` | Send a job's records in one request (under `records`) instead of one request per record (under `record`). See [Batching scope](#batching-scope) |
| `params` | `dict` | `None` | URL query parameters |
| `body` | `dict` | `None` | Static fields merged into every request body |
| `retry_config` | `RetryConfig` | `None` | Retry policy |
| `health_check_enabled` | `bool` | `True` | Check endpoint before running |

## Per-Record Requests (Default)

With `batch_requests=False` (the default), each record is sent as its own request, with the
record placed under the `record` key in the body:

```python
from reflowfy import AbstractPipeline, paginated_api_source, api_destination

class WebhookPipeline(AbstractPipeline):
    name = "webhook_sync"

    def define_source(self, runtime_params):
        return paginated_api_source(
            base_url="https://source-api.example.com",
            endpoint="/records",
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return api_destination(
            url="https://webhook.example.com/ingest",
            method="POST",
            auth_type="bearer",
            auth_token="my-token",
            timeout=10.0,
        )
```

## Batched Requests

With `batch_requests=True`, all of a job's records are sent in a single request, under the
`records` key in the body:

```python
api_destination(
    url="https://api.example.com/bulk",
    batch_requests=True,
    headers={"X-Source": "reflowfy"},
)
```

## Batching scope

`batch_requests` batches at the **job** level, not the whole pipeline run. A run is sharded by
the `PipelineRunner` into multiple jobs, each carrying its own slice of records, and each job is
processed independently by a worker. The flag controls how a single job's records map to HTTP
requests:

- **`batch_requests=True`** → one request per **job**, carrying that job's records under `records`.
- **`batch_requests=False`** → one request per **record** within the job, under `record`.

## Static Body Fields

Merge extra fields into every request body alongside the record:

```python
api_destination(
    url="https://api.example.com/events",
    body={"source": "reflowfy", "version": "1"},
)
```

## With Retry Policy

```python
from reflowfy.destinations.base import RetryConfig

api_destination(
    url="https://api.example.com/webhook",
    retry_config=RetryConfig(max_attempts=3, wait_seconds=1.5),
)
```
