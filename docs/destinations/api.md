---
sidebar_position: 2
---

# HTTP API Destination (Webhooks)

The `ApiDestination` sends records to HTTP endpoints. Supports individual or batched requests, authentication, custom headers, retry, and optional health checks.

## Import

```python
from reflowfy import api_destination
# or
from reflowfy.destinations.api import ApiDestination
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
| `batch_requests` | `bool` | `False` | Send all records in a single request |
| `params` | `dict` | `None` | URL query parameters |
| `body` | `dict` | `None` | Static fields merged into every request body |
| `retry_config` | `RetryConfig` | `None` | Retry policy |
| `health_check_enabled` | `bool` | `True` | Check endpoint before running |

## Per-Record Requests (Default)

Each record is sent as a separate POST request:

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

Send all records in a single request body:

```python
api_destination(
    url="https://api.example.com/bulk",
    batch_requests=True,
    headers={"X-Source": "reflowfy"},
)
```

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
