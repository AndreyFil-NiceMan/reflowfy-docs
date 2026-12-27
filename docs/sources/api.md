---
sidebar_position: 3
---

# HTTP API Source

`id_based_api_source` fetches records from a REST API **by id**. Its mode is chosen by `endpoint_template`:

- **Per-id mode**: `{id}` in `endpoint_template` (or with a format, `{id:05d}`) sends one request per id (`GET /users/42`). Ids are grouped `batch_size` per job.
- **Batch mode**: no `{id}` sends one request whose body you build (`POST /users/batch` with `{"ids": [...]}`). The run is one job.

There is no built-in source that pages through an API (`page=1..N`, cursors, `Link` headers): the former `paginated_api_source` is gone. Write a [custom source](./custom-sources.md) whose `split()` yields one source per page.

## Import

```python
from reflowfy import id_based_api_source
```

## Configuration

| Parameter | Type | Default | Description |
|---|---|---|---|
| `base_url` | `str` | required | Base URL, e.g. `"https://api.example.com"` |
| `endpoint_template` | `str` | required | Path. Include `{id}` for per-id mode |
| `ids` | `list` | `None` | The ids. `[]` means no ids (up to 1.1.18 it was treated as `None`). A whole record is refused. When `None`, taken from the job's `pushed_records` (in a [PushPipeline](../core-concepts/pipelines/push-pipeline.md)), else from a runtime parameter `ids` |
| `batch_size` | `int` | `50` | Per-id mode: ids per job |
| `method` | `str` | `"GET"` | HTTP method |
| `headers` | `dict` | `None` | Extra request headers |
| `auth_type` | `str` | `None` | `"bearer"` (`Authorization: Bearer ...`), `"apikey"` (`X-API-Key: ...`) or `"basic"` (token is `"user:password"`). Any other value raises `ValueError` |
| `auth_token` | `str` | `None` | The credential. Pass it as `secret("ENV")` |
| `response_key` | `str` | `None` | Dotted key of the record list in the response (`"data.users"`). `None`: the response is the list. Batch mode only |
| `body` | any | `None` | Request body, sent verbatim: a `dict`/`list` as JSON, a `str`/`bytes` as a raw body (set `Content-Type` in `headers`). Not sent with `GET`/`HEAD` in per-id mode |
| `params` | `dict` | `None` | Query-string parameters added to every request, beside any in `endpoint_template` |
| `timeout` | `float` | `30` | Seconds a request may take to connect, and to wait for each part of the answer. After 1.3.0 |
| `health_check_enabled` | `bool` | `True` | Set `False` to skip the `HEAD /` health check |
| `retry` | `RetryConfig` | `None` | Retry a failed fetch inside the job. See [Retries](../operations/retries.md) |

Unknown arguments raise `TypeError`. The arguments `batch_id_key`, `request_body`, `query_params`, `data_key`, `ids_source` and `ids_field` were removed: build the body yourself with `body=`, use `params=` for the query string and `response_key=` for the record list.

## Per-id mode

```python
from reflowfy import AbstractPipeline, RuntimeParams, console_destination, id_based_api_source, secret


class UserDetailsPipeline(AbstractPipeline[RuntimeParams]):
    name = "user_details"

    def define_source(self, runtime_params: RuntimeParams):
        return id_based_api_source(
            base_url="https://api.example.com",
            endpoint_template="/users/{id}",
            ids=[1, 2, 3, 42],
            batch_size=2,  # two jobs of two ids
            auth_type="bearer",
            auth_token=secret("USERS_API_TOKEN"),
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return console_destination()
```

An id is percent-encoded into the URL, so `A1/b` asks for `/users/A1%2Fb`. **Pass ids as they are; don't encode them yourself**, or they are encoded twice.

Each response becomes one record, `{"data": response_json}`, an empty one (`{}`, `[]`, `0`, `null`) included. An id that answers **404** is skipped (the API says it does not exist). Any other failure (5xx, 429, 401/403, a timeout, a dropped connection) raises `SourceError` and fails the job, so it can be retried instead of completing with that id missing. An answer that is not JSON raises `SourceContractError`, naming the id, and is not retried.

With a `POST`/`PUT`/`PATCH` and a dict `body`, `{id}` in its string values is replaced per request (as it is, not encoded):

```python
# POST /users/1   body: {"ref": "1"}
id_based_api_source(
    base_url="https://api.example.com",
    endpoint_template="/users/{id}",
    method="POST",
    ids=[1, 2, 3],
    body={"ref": "{id}"},
)
```

## Batch mode

Without `{id}`, one request is sent with the `body` you built, and the records are read from the response (`response_key`). Each item of that list becomes `{"data": item}`, and `null` in place of the list is no records. Without `response_key`, a response that is a text, a number or `true`/`false` raises `SourceContractError`, which is not retried. With it, a single value or object at the key is one record: `{"users": "maintenance"}` read with `response_key="users"` gives `{"data": "maintenance"}`.

```python
# POST /users/batch  body: {"ids": [1, 2, 3]}  ->  records from response["users"]
id_based_api_source(
    base_url="https://api.example.com",
    endpoint_template="/users/batch",
    method="POST",
    body={"ids": [1, 2, 3]},
    response_key="users",
)

# A raw JSON array as the body: POST /users/batch  body: [1, 2, 3]
id_based_api_source(
    base_url="https://api.example.com",
    endpoint_template="/users/batch",
    method="POST",
    body=[1, 2, 3],
)
```

## Ids pushed in the run: with a PushPipeline

The usual way to feed ids is a [PushPipeline](../core-concepts/pipelines/push-pipeline.md): the caller sends `{"records": [...]}` to `/run`, the pipeline cuts them into jobs of `records_per_job`, and `define_source` is called once per job. [It gets the job's records](../core-concepts/pipelines/push-pipeline.md#the-pushed-records-are-keys): take the ids out of them, for `ids=` or, in batch mode, for the body:

```python
from reflowfy import PushPipeline, RuntimeParams, console_destination, id_based_api_source, secret


class EnrichUsers(PushPipeline[RuntimeParams]):
    name = "enrich_users"
    records_per_job = 200

    def define_source(self, records, runtime_params: RuntimeParams):
        return id_based_api_source(
            base_url="https://api.example.com",
            endpoint_template="/users/batch",
            method="POST",
            body={"ids": [r["id"] for r in records]},
            response_key="users",
            auth_type="apikey",
            auth_token=secret("USERS_API_KEY"),
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return console_destination()
```

```bash
curl -X POST http://localhost:8000/pipelines/enrich_users/run \
  -H "Content-Type: application/json" \
  -d '{"records": [{"id": 1}, {"id": 2}, {"id": 42}]}'
```

## Errors

Error messages describe the response without its body, which can hold record data or credentials:

```text
id_based_api: HTTP 503 Service Unavailable (application/json, 812 bytes) for id 42
```

The first 200 characters of the response body are logged at debug level. Failures raise `SourceError`, which `retry=` and `job_retry` retry by default.

## Health check

`health_check()` sends `HEAD /` to `base_url` and is healthy below status 500. Turn it off with `health_check_enabled=False` for APIs that refuse `HEAD`.
