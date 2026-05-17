---
sidebar_position: 3
---

# HTTP API Source (Paginated)

The `PaginatedAPISource` fetches data from REST APIs with built-in support for multiple pagination styles: **offset**, **page**, **cursor**, and **Link header**.

## Import

```python
from reflowfy import paginated_api_source
# or
from reflowfy.sources.api import PaginatedAPISource
```

## Configuration

| Parameter | Type | Default | Description |
|---|---|---|---|
| `base_url` | `str` | required | Base API URL |
| `endpoint` | `str` | required | API endpoint path |
| `method` | `str` | `"GET"` | HTTP method |
| `pagination_type` | `str` | `"offset"` | `offset`, `page`, `cursor`, or `link` |
| `page_size` | `int` | `100` | Records per page |
| `auth_type` | `str` | `None` | `bearer`, `apikey`, or `basic` |
| `auth_token` | `str` | `None` | Token or credentials |
| `headers` | `dict` | `{}` | Custom HTTP headers |
| `data_key` | `str` | `"data"` | Response key containing records |
| `total_key` | `str` | `"total"` | Response key containing total count |
| `timeout` | `float` | `30.0` | Request timeout in seconds |
| `health_check_enabled` | `bool` | `True` | Check connectivity before running |

## Offset Pagination Example

```python
from reflowfy import AbstractPipeline, paginated_api_source, console_destination

class UsersPipeline(AbstractPipeline):
    name = "api_users"

    def define_source(self, runtime_params):
        return paginated_api_source(
            base_url="https://api.example.com",
            endpoint="/users",
            pagination_type="offset",
            page_size=100,
            auth_type="bearer",
            auth_token="my-api-token",
            data_key="users",
            total_key="total_count",
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return console_destination()
```

## Cursor Pagination Example

```python
paginated_api_source(
    base_url="https://api.example.com",
    endpoint="/events",
    pagination_type="cursor",
    cursor_param="after",
    cursor_response_key="next_cursor",
    page_size=200,
)
```

## Authentication Types

```python
# Bearer token
paginated_api_source(..., auth_type="bearer", auth_token="my-token")

# API key header
paginated_api_source(..., auth_type="apikey", auth_token="my-key")

# Basic auth (user:password)
paginated_api_source(..., auth_type="basic", auth_token="user:password")
```
