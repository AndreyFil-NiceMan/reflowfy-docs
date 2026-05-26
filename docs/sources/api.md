---
sidebar_position: 3
---

# HTTP API Sources

Reflowfy provides two HTTP API sources: `IDBasedAPISource` for fetching records by ID, and `PaginatedAPISource` for paginated REST endpoints.

---

# ID-Based API Source

The `IDBasedAPISource` fetches records by ID. The operating mode is **auto-detected** from `endpoint_template`:

- **Per-ID mode** — `{id}` appears in `endpoint_template` → one request per ID (e.g. `GET /users/42`)
- **Batch mode** — no `{id}` → one request with all IDs in the body (e.g. `POST /users/batch`)

## Import

```python
from reflowfy import id_based_api_source
# or
from reflowfy.sources.api import IDBasedAPISource
```

## Configuration

| Parameter | Type | Default | Description |
|---|---|---|---|
| `base_url` | `str` | required | Base API URL |
| `endpoint_template` | `str` | required | Endpoint path; include `{id}` for per-ID mode |
| `ids` | `list` | `[]` | Static list of IDs to fetch |
| `ids_source` | `BaseSource` | `None` | Another source whose records supply the IDs |
| `ids_field` | `str` | `"id"` | Field to extract IDs from `ids_source` records |
| `method` | `str` | `"GET"` | HTTP method |
| `headers` | `dict` | `{}` | Custom HTTP headers |
| `auth_type` | `str` | `None` | `bearer` or `apikey` |
| `auth_token` | `str` | `None` | Token for the chosen auth scheme |
| `batch_size` | `int` | `50` | IDs per job (per-ID) or records per job (batch) |
| `timeout` | `float` | `30.0` | Request timeout in seconds |
| `batch_id_key` | `str` | `"ids"` | Body key for the IDs list in batch mode; `None` sends a raw JSON array |
| `data_key` | `str` | `None` | Dotted response key containing records; `None` means the response is the list |
| `request_body` | `dict` | `{}` | Extra body fields merged into every request; string values support `{id}` substitution in per-ID mode |
| `query_params` | `dict` | `{}` | Extra query-string parameters appended to every request |
| `health_check_enabled` | `bool` | `True` | Check connectivity before running |

## Per-ID Mode Example

```python
from reflowfy import AbstractPipeline, id_based_api_source, console_destination

class UserDetailsPipeline(AbstractPipeline):
    name = "user_details"

    def define_source(self, runtime_params):
        return id_based_api_source(
            base_url="https://api.example.com",
            endpoint_template="/users/{id}",
            ids=[1, 2, 3, 42],
            auth_type="bearer",
            auth_token="my-api-token",
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return console_destination()
```

## Batch Mode Examples

```python
# Object body: POST /users/batch  →  {"ids": [1, 2, 3]}
id_based_api_source(
    base_url="https://api.example.com",
    endpoint_template="/users/batch",
    method="POST",
    ids=[1, 2, 3],
    batch_id_key="ids",
    data_key="users",
)

# Raw list body: POST /users/batch  →  [1, 2, 3]
id_based_api_source(
    base_url="https://api.example.com",
    endpoint_template="/users/batch",
    method="POST",
    ids=[1, 2, 3],
    batch_id_key=None,
    data_key="users",
)

# Merged body: PATCH /users/bulk  →  {"ids": [1, 2, 3], "status": "active"}
id_based_api_source(
    base_url="https://api.example.com",
    endpoint_template="/users/bulk",
    method="PATCH",
    ids=[1, 2, 3],
    request_body={"status": "active"},
)
```

## Per-ID POST with Dynamic Body

String values in `request_body` support `{id}` substitution in per-ID mode:

```python
# POST /users/1  body: {"ref": "1"}
id_based_api_source(
    base_url="https://api.example.com",
    endpoint_template="/users/{id}",
    method="POST",
    ids=[1, 2, 3],
    request_body={"ref": "{id}"},
)
```

## IDs from Another Source

You can feed IDs dynamically from any other source using `ids_source`:

```python
from reflowfy import id_based_api_source
from reflowfy.sources.sql import sql_source

id_based_api_source(
    base_url="https://api.example.com",
    endpoint_template="/orders/{id}",
    ids_source=sql_source(...),
    ids_field="order_id",
)
```

## Authentication Types

```python
# Bearer token
id_based_api_source(..., auth_type="bearer", auth_token="my-token")

# API key header (X-API-Key)
id_based_api_source(..., auth_type="apikey", auth_token="my-key")
```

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
