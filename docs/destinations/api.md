---
description: "api_destination sends a job's records to an HTTP endpoint: one request per job, or one per record with URL, query and header templates."
sidebar_position: 2
---

# HTTP API Destination (Webhooks)

`api_destination` sends records to an HTTP endpoint. It works in two modes:

- **Per job (default):** one request per job, with a `body=` you build yourself from the job's
  records in `define_destination`.
- **Per record (`per_record=True`):** one request per record, the record as the body, with
  `{field}` placeholders in the URL, query parameters and headers filled from each record.

## Import

```python
from reflowfy import api_destination
```

## Configuration

| Parameter | Type | Default | Description |
|---|---|---|---|
| `url` | `str` | required | Target URL. In per-record mode it may hold `{field}` placeholders |
| `method` | `str` | `"POST"` | HTTP method, e.g. `POST`, `PUT`, `PATCH`. `GET` and `HEAD` take no `body` |
| `headers` | `dict \| callable` | `None` | Request headers. Per-record mode: values may hold `{field}` placeholders, or pass a function of the record |
| `auth_type` | `str` | `None` | `"bearer"`, `"apikey"` or `"basic"` |
| `auth_token` | `str` | `None` | The credential. For `"basic"` pass `"user:password"` |
| `timeout` | `float \| None` | `30.0` | Request timeout in seconds: a number `> 0`, or `None` for no timeout. Anything else (a string, `0`, a negative number, a `bool`) raises `ValueError` naming `timeout=` when the destination is built, in `define_destination` |
| `params` | `dict` | `None` | URL query parameters. Per-record mode: values may hold `{field}` placeholders |
| `body` | any | `None` | Per-job mode: the request body, sent verbatim |
| `retry_config` | `RetryConfig` | 3 attempts | Retry policy. Anything but a `RetryConfig` or `None` raises `TypeError` when the destination is built. See [Errors and retries](#errors-and-retries) |
| `health_check_enabled` | `bool` | `True` | Probe the host before sending |
| `dedup_identity` | any JSON value | `None` | What identifies this destination for content deduplication |
| `per_record` | `bool` | `False` | One request per record |
| `body_field` | `str` | `None` | Per-record mode: send only `record[body_field]` as the body |
| `params_field` | `str` | `None` | Per-record mode: merge the dict in `record[params_field]` into the query parameters |

Authentication headers: `bearer` sends `Authorization: Bearer <token>`, `apikey` sends
`X-API-Key: <token>`, and `basic` sends `Authorization: Basic ...` built from `"user:password"`.
An unknown `auth_type` raises `ValueError` when `api_destination(...)` is called (in
`define_destination`), not at the first send, instead of silently sending no auth.
`auth_type` with an empty or `None` `auth_token` raises `ValueError` before any request is sent
(for example `secret("TOKEN")` of an empty variable); it used to send the requests without
credentials. `basic` needs a token of the form `username:password`, else `ValueError`. The
message never contains the token.

## Per job: build the body yourself

By default the destination sends **exactly one request per job**, with `body` verbatim:

- a `dict` or `list` is sent as JSON (`Content-Type: application/json`);
- a `str` or `bytes` is sent as a raw body (set your own `Content-Type` in `headers`);
- `None` sends a request with no body.

`body=` with `method="GET"` or `"HEAD"` raises `ValueError` when the destination is built
(`method=GET sends no body; pass the values as params= or use POST/PUT/PATCH`): many servers drop
or refuse such a body, so it used to be a silent mistake.

The records are not added to the body for you. Build it from `records` in `define_destination`:

```python
import os

from reflowfy import AbstractPipeline, RuntimeParams, api_destination, sql_source


class WebhookParams(RuntimeParams, total=False):
    tenant: str


class WebhookPipeline(AbstractPipeline[WebhookParams]):
    name = "webhook_sync"

    def define_source(self, runtime_params):
        return sql_source(
            connection_url=os.environ["SOURCE_DB_URL"],
            query="SELECT * FROM events",
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return api_destination(
            url="https://webhook.example.com/ingest",
            body={
                "tenant": runtime_params.get("tenant"),
                "events": [record["data"] for record in records],
            },
            auth_type="bearer",
            auth_token=os.environ["WEBHOOK_TOKEN"],
            timeout=10.0,
        )
```

`define_destination` runs once per job, so each job sends its own slice of the records.

## Per record: one request each

With `per_record=True` the destination works like the Kafka destination: one request per record,
with the record itself as the body. `{field}` placeholders in the URL are filled from each record
and URL-encoded.

```python
api_destination(
    url="https://api.example.com/users/{data.user_id}",
    method="PUT",
    per_record=True,
    body_field="data",  # send record["data"], not the {"data": ...} wrapper
)
```

- `body` cannot be combined with `per_record=True`.
- `body_field="x"` sends only `record["x"]`. Records without the field, or that are not dicts,
  are sent whole.
- Up to 16 requests are in flight per job (`TRANSFORM_CONCURRENCY`, or the `concurrency` of a
  surrounding [`@destination(per_record=True)`](./per-record-destinations.md)), so requests may
  land out of order.
- After a request fails, no new request starts, but the ones in flight finish. Cancelling one
  the server already received would lose track of it. Then the first failure is raised.
- Per-record mode needs no `dedup_identity`: the records are not part of the destination's
  config.

### Query parameters per record

`{field}` placeholders in `params` values are filled from each record. A value that is a single
placeholder (`"{field}"`) keeps the record value's type, so a list repeats the parameter; anything
else is formatted as text. `httpx` does the URL encoding.

A filled `params` value must be a scalar or a list of scalars. A record whose value is a dict, or a
list holding a dict or a list, fails the job before any request is sent, with a `ValueError` naming
the parameter and the record's position (`params['v'] on record 2 of 3 is a dict; a query parameter
is a scalar or a list of scalars`); it used to be sent as its Python repr (`v={'a': 1}`). Send such
a value in the body, or JSON-encode it in a transformation.

`params_field="query"` merges the dict in `record["query"]` over `params` (the record wins on a
shared key, and a `None` value removes a parameter) and leaves that field out of the body:

```python
api_destination(
    url="https://api.example.com/users/{user_id}",
    per_record=True,
    params={"tenant": "acme", "version": "{version}"},  # fixed, and from record["version"]
    params_field="query",  # record["query"] = {"dry_run": "true"} is merged in
)
```

A record without `params_field` uses `params` alone; a `params_field` that is not a dict fails the
job. When no record of the job has the key, the destination logs the warning
`api_params_field_unmatched`: `params_field` is a top-level key, not a path, so a key nested
under `data` (as `mock_source` and `TypedRecord` records hold it) is not found.

### Headers per record

In per-record mode, a `headers` value with a `{field}` placeholder is filled for each request,
while the others are sent on every request. For anything computed, pass a function of the record
that returns a `{name: value}` mapping of strings (or `None`):

```python
api_destination(
    url="https://api.example.com/events",
    per_record=True,
    headers={"X-Source": "reflowfy", "X-Tenant": "{tenant}"},
)

api_destination(
    url="https://api.example.com/events",
    per_record=True,
    headers=lambda record: {"X-Request-Id": str(record["id"])},
)
```

A headers function is only allowed with `per_record=True`.

Header values that are not ASCII (`"café"`), whether static, templated or returned by a
function, are sent UTF-8 encoded.

### Templates

`{field}` is `record["field"]` and `{data.region}` walks nested dicts. Nothing is evaluated (it is
not `str.format`). **Every request is built before the first one is sent**, so a record missing a
placeholder field (`TemplateError`), a non-dict `params_field`, or a headers function that raises
fails the job with nothing sent. These errors are not retried, and they name the record's position,
never its values.

`body_field` and `params_field` name a top-level key; a dotted path like `"data.payload"` is not
followed. Templates in `url`, `params` and `headers` do follow dotted paths.

## Errors and retries

| Response | What happens |
|---|---|
| 2xx | Success |
| 4xx other than 408, 425, 429 | `PermanentDestinationError`: **not retried**, the job fails at once (check the URL, payload and credentials) |
| 408, 425, 429, 5xx, connection errors | `DestinationError`: retried according to `retry_config` |
| A request that cannot be built (`ValueError` or `TypeError`, for example a bad URL), or one httpx refuses to send (an illegal header value, a URL with no or a wrong scheme) | `PermanentDestinationError` (`Invalid request: ValueError`, `Invalid request: LocalProtocolError`): **not retried**. Only the error type is named, since httpx quotes the header value (a token or a record value); httpx's own error is not chained, so the job's stored traceback does not quote it either |
| 429 or 503 with `Retry-After` | The wait before the next attempt is the server's `Retry-After` (seconds or an HTTP date), capped at `retry_config.max_wait_seconds` |

Error messages carry the status, content type and size, for example
`HTTP 404 Not Found (application/json, 812 bytes)`, but **never the response body**, which may echo
record data. The first 200 characters of the body are logged at debug level only. In per-record
mode the message also names the record's position (`record 2 of 3: HTTP 404 ...`).

A connection error names the host it could not reach, as `scheme://host[:port]` (never the
path, query or credentials, which can hold tokens and record values):
`Request failed: ConnectError: All connection attempts failed (to http://localhost:9000)`.

```python
from reflowfy import RetryConfig, api_destination

api_destination(
    url="https://api.example.com/webhook",
    body={"ping": True},
    retry_config=RetryConfig(max_attempts=5, min_wait_seconds=1.0, max_wait_seconds=30.0),
)
```

In per-record mode a retry sends only the records the failed attempt did not deliver: requests
that got a 2xx are not sent again (log `destination_retry_resumed`). In per-job mode a retry
re-sends the one request. A job re-run later (`job_retry`, `/retry-failed`, a worker that died)
starts from the beginning and re-sends everything, so make the endpoint idempotent (a PUT or an
upsert) when that matters.

`PermanentDestinationError` is exported from `reflowfy`, so a custom destination or a
`retry_on`/`never_retry` setting can refer to it.

## Health check

Before a job sends, the destination sends one `HEAD` request to the host (the URL up to its first
`{` placeholder), falling back to `OPTIONS` if `HEAD` fails. A status below 500 counts as
healthy, and so does `501 Not Implemented` (the server is up and does not handle the probe's
method). Any other 5xx is unhealthy and logs the warning `health_check_failed` with the
`status_code` and the `probe` method (`HEAD` or `OPTIONS`). The job's error names it too:
`Destination health check failed: API destination: HEAD https://api.example.com answered HTTP 503`.
A probe that cannot connect names the host the same way:
`API destination http://localhost:9000: ConnectError: ...`. A failed probe is retried once after one second before the job fails. On a worker, a
healthy result is reused for 30 seconds by every job calling the same host with the same client
settings.

A stub server used in tests passes the check even with no `HEAD` or `OPTIONS` handler, as long
as it does not answer those with a 5xx other than 501. Turn the check off with
`health_check_enabled=False`.

## Deduplication: `dedup_identity`

With `enable_duplicate_records = False`, each record's dedup hash includes the destination's
config. In per-job mode the config contains the `body`, which carries the records (or something
that changes every run, like a timestamp), so nothing would ever match. Pass `dedup_identity`, any
JSON value naming the real target, instead:

```python
api_destination(
    url="https://crm.example.com/customers/bulk",
    body={"customers": [record["data"] for record in records]},
    dedup_identity={"target": "crm", "endpoint": "customers"},
)
```

Once `dedup_identity` is set it replaces the whole config in the hash, URL included, so name the
target inside it. Per-record mode does not need it. See
[Deduplication](../operations/deduplication.md).

## Shared clients

On a worker, one HTTP client is shared by every job calling the same scheme and host with the same
client headers, auth and timeout. A connection error evicts it, so the retry gets a fresh client.
See [Connection pool per worker](../core-concepts/destinations.md#connection-pool-per-worker).
