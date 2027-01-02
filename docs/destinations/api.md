---
description: "api_destination sends a job's records to an HTTP endpoint: one request per job, or one per record with URL, query and header templates."
sidebar_position: 3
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
| `method` | `str` | `"POST"` | HTTP method, e.g. `POST`, `PUT`, `PATCH` |
| `headers` | `dict \| callable` | `None` | Request headers, text to text (`{"X-Retry": "5"}`; a number is refused when the destination is built). Per-record mode: values may hold `{field}` placeholders, or pass a function of the record |
| `auth_type` | `str` | `None` | `"bearer"`, `"apikey"` or `"basic"` |
| `auth_token` | `str` | `None` | The credential. For `"basic"` pass `"user:password"` |
| `timeout` | `float` | `30.0` | Seconds each step of a request may take. See [Timeouts](#timeouts) |
| `params` | `dict` | `None` | URL query parameters, added to any the URL already has. Per-record mode: values may hold `{field}` placeholders |
| `body` | any | `None` | Per-job mode: the request body, sent verbatim. Per-record mode: a function of the record that returns its body, or one value sent with every record |
| `retry_config` | `RetryConfig` | 3 attempts | Retry policy. See [Errors and retries](#errors-and-retries) |
| `health_check_enabled` | `bool` | `True` | Probe the host before sending |
| `dedup_identity` | any JSON value | `None` | What identifies this destination for content deduplication |
| `per_record` | `bool` | `False` | One request per record |
| `body_field` | `str` | `None` | Per-record mode: send only `record[body_field]` as the body. Not together with `body` |
| `params_field` | `str` | `None` | Per-record mode: merge the dict in `record[params_field]` into the query parameters |

Authentication headers: `bearer` sends `Authorization: Bearer <token>`, `apikey` sends
`X-API-Key: <token>`, and `basic` sends `Authorization: Basic ...` built from `"user:password"`.
An unknown `auth_type` raises an error instead of silently sending no auth.

## Per job: build the body yourself

By default the destination sends **exactly one request per job**, with `body` verbatim:

- a `dict` or `list` is sent as JSON (`Content-Type: application/json`);
- a `str` or `bytes` is sent as a raw body (set your own `Content-Type` in `headers`);
- `None` sends a request with no body. For `POST`, `PUT` and `PATCH` the log says once that the
  job's records are not in the request (`api_request_without_body`). A `{field}` placeholder in
  `url`, `params` or `headers` is refused here: only `per_record=True` fills one.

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

- `body` chooses what is sent instead of the whole record. See [Body per record](#body-per-record).
- `body_field="x"` sends only `record["x"]`. Records without the field, or that are not dicts,
  are sent whole.
- Up to 16 requests are in flight per job (`TRANSFORM_CONCURRENCY`, or the `concurrency` of a
  surrounding [`@destination(per_record=True)`](./per-record-destinations.md)), so requests may
  land out of order.
- Per-record mode needs no `dedup_identity`, unless you pass a `body` that changes on every run.
  See [Body per record](#body-per-record).

### Body per record

Pass `body` a function of the record to send a part of it, or anything built from it:

```python
api_destination(
    url="https://api.example.com/users/{id}",
    per_record=True,
    body=lambda record: record["x"],  # only this part is sent
)
```

- What it returns is sent as `body` is in per-job mode: a `dict` or `list` as JSON, a `str` or
  `bytes` as it is, and `None` as a request with no body.
- A function that raises, for example on a record without `"x"`, fails the job with nothing sent.
  `body_field="x"` sends such a record whole instead.
- A `body` that is not a function is sent as it is with every record, for example
  `body={"status": "shipped"}` with the ID in the URL. `{field}` placeholders in it are not filled.
- The function gets the whole record, `params_field` included. It may be called more than once for
  a record, so it must not change it.
- With [content deduplication](../operations/deduplication.md), what `body` sends counts too, also
  when the pipeline has a `dedup_key`. If it holds something that changes on every run, such as a
  timestamp, every record looks new and is sent again. Pass `dedup_identity`, for example
  `dedup_identity="crm-users"`, to leave it out. `body_field` does not count this way.
- Do not pass `body=records` here: every record's request would carry all of them.

### Query parameters per record

`{field}` placeholders in `params` values are filled from each record. A value that is a single
placeholder (`"{field}"`) keeps the record value's type, so a list repeats the parameter; anything
else is formatted as text. `httpx` does the URL encoding.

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
job.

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

### Templates

`{field}` is `record["field"]` and `{data.region}` walks nested dicts. Nothing is evaluated (it is
not `str.format`). **Every request is built before the first one is sent**, so a record missing a
placeholder field (`TemplateError`), a non-dict `params_field`, a body that is not JSON, or a
`headers` or `body` function that raises fails the job with nothing sent. These errors are not retried, and they name the record's position,
never its values.

In a query parameter, a header or a longer string, `True` and `False` are written `true` and
`false` and `None` is empty. A dict or a list has no such text and fails the job, and so does a
header value with a line break or another control character in it.

The same goes for a value that would send the request to another URL: `None` or an empty value in
the URL's path, or a path segment that becomes `.` or `..`. `/users/{id}` never turns into
`/users/None` or `/users/`.

`body_field` and `params_field` name a top-level key; a dotted path like `"data.payload"` is not
followed. Templates in `url`, `params` and `headers` do follow dotted paths.

## Errors and retries

| Response | What happens |
|---|---|
| 2xx | Success, even if the rest of the response cannot be read: the record is not sent again |
| 3xx | `PermanentDestinationError`: redirects are not followed. Use the address it redirects to |
| 4xx other than 408, 425, 429 | `PermanentDestinationError`: **not retried**, the job fails at once (check the URL, payload and credentials) |
| 408, 425, 429, 5xx, connection errors | `DestinationError`: retried according to `retry_config` |
| 429 or 503 with `Retry-After` | The wait before the next attempt is the server's `Retry-After` (seconds or an HTTP date), kept between `min_wait_seconds` and `max_wait_seconds` of `retry_config` |

Error messages carry the status, content type and size, for example
`HTTP 404 Not Found (application/json, 812 bytes)`, but **never the response body**, which may echo
record data. The first 200 characters of the body are logged at debug level only. In per-record
mode the message also names the record's position (`record 2 of 3: HTTP 404 ...`).

```python
from reflowfy import RetryConfig, api_destination

api_destination(
    url="https://api.example.com/webhook",
    body={"ping": True},
    retry_config=RetryConfig(max_attempts=5, min_wait_seconds=1.0, max_wait_seconds=30.0),
)
```

**In per-record mode each request has its own retries.** A request that fails is retried alone, and
the ones already accepted are not sent again. When one request runs out of attempts, no new ones
start, the ones in flight finish, and the job fails.

A **job** that runs again (`job_retry`, `/retry-failed`, a lost worker) sends all its records again,
and a request that timed out may have been accepted. Make the endpoint idempotent (a PUT or an
upsert) when that matters.

`PermanentDestinationError` is exported from `reflowfy`, so a custom destination or a
`retry_on`/`never_retry` setting can refer to it.

## Timeouts

`timeout` applies to each step of a request: connecting, sending the body, and each read of the
response. A whole request may take at most **5 times `timeout`** (150 seconds by default), so a
response that trickles in cannot hold the job. A request that times out is retried like a
connection error.

## Health check

Before a job sends, the destination sends one `HEAD` request to the host (the URL up to its first
`{` placeholder), falling back to `OPTIONS` if `HEAD` fails. A status below 500 counts as
healthy. A failed probe is retried once after one second before the job fails. On a worker, a
healthy result is reused for 30 seconds by every job calling the same host with the same client
settings. A URL whose **host** holds a placeholder (`https://{tenant}.example.com/...`) is not
probed.

A stub server used in tests needs to answer `HEAD`. Turn the check off with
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
target inside it. Per-record mode needs it only for a
`body` that [changes on every run](#body-per-record). See
[Deduplication](../operations/deduplication.md).

## Shared clients

On a worker, one HTTP client is shared by every job calling the same scheme and host with the same
client headers, auth and timeout. A connection error evicts it, so the retry gets a fresh client.
**Cookies are never kept**: a `Set-Cookie` in a response is ignored, so an endpoint that needs a
session cookie must get it through `headers`.
See [Connection pool per worker](../core-concepts/destinations.md#connection-pool-per-worker).
