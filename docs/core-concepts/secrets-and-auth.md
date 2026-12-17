---
description: "Keep credentials out of job messages and API answers with secret(), redaction, and the REFLOWFY_API_TOKEN bearer token."
sidebar_position: 9
---

# Secrets and API Auth

Three things keep credentials out of places they should not be:

- **`secret("ENV_NAME")`** keeps a source's credential out of job messages and the database: only the variable's name travels.
- **Redaction** hides credentials in every row the services return (jobs, executions, schedules, DLQ jobs).
- **`REFLOWFY_API_TOKEN`** puts a bearer token in front of the API and the ReflowManager.

## Why sources need `secret()`

A job message carries the source's configuration, which the worker uses to rebuild the source (see [Sources](./sources.md#planning-on-the-manager-fetching-on-the-worker)). A password written into that configuration is therefore copied into every job row in Postgres and every Kafka message of the run. `secret()` replaces the value with a reference:

```python
from reflowfy import AbstractPipeline, RuntimeParams, console_destination, secret, sql_source


class OrdersPipeline(AbstractPipeline[RuntimeParams]):
    name = "orders"

    def define_source(self, runtime_params: RuntimeParams):
        return sql_source(
            connection_url=secret("ORDERS_DB_URL"),
            query="SELECT * FROM orders",
            id_column="id",
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return console_destination()
```

How it works:

1. `secret("ORDERS_DB_URL")` reads the variable in the process that calls it and returns a string holding its value, so the source uses it like any other string. It remembers the variable's name (its `repr` is `secret('ORDERS_DB_URL')`, never the value).
2. When the run is planned, the configuration is serialized with `{"$secret": "ORDERS_DB_URL"}` in place of the value.
3. Each worker reads `ORDERS_DB_URL` from **its own** environment when it rebuilds the source.

Set the variable on the **manager and every worker**: the manager uses it to plan (an SQL source runs `MIN`/`MAX`, Elasticsearch counts and opens a point-in-time), the workers to fetch. If it is unset, `secret()` raises `SecretError` (exported from `reflowfy`):

```text
secret('ORDERS_DB_URL'): environment variable ORDERS_DB_URL is not set in this process
(the manager plans with it and every worker fetches with it, so set it on both)
```

There is no default value on purpose: a default would not travel with the name, so a worker without the variable would silently use something else. `reflowfy test` needs the variable in your shell too.

**Call `secret()` inside the hook** (`define_source`, `define_destination`), not at module level. A module-level `DB_URL = secret("ORDERS_DB_URL")` runs when the file is imported, so with the variable unset the **whole file** fails to load: every pipeline in it is missing, not just the one that needs the variable. Inside the hook, only a run of that pipeline fails, with the `SecretError` above.

`secret()` works anywhere a source takes a string, including inside a tuple or dict:

```python
elastic_source(url="https://es:9200", index="logs-*", base_query={"query": {"match_all": {}}},
               auth=("reader", secret("ELASTIC_PASSWORD")))
id_based_api_source(base_url="https://api.example.com", endpoint_template="/users/{id}",
                    auth_type="bearer", auth_token=secret("USERS_API_TOKEN"))
s3_source(bucket="data", aws_access_key_id=secret("AWS_ACCESS_KEY_ID"),
          aws_secret_access_key=secret("AWS_SECRET_ACCESS_KEY"))
```

Destinations and transformations are built on the worker from `define_destination` / `define_transformations` and are not serialized, so reading a credential there with `os.environ` (or `secret()`, which fails clearly when the variable is missing) is enough.

### The warning for literal credentials

When a source configuration holds a literal credential at planning time, the manager logs a warning once per pipeline, source type and field:

```text
Source SqlSource field 'connection_url' holds a literal credential, which is stored in every
job row and Kafka message of this pipeline; pass it as secret("ENV_NAME") so only the
variable name is sent
```

Its `event` is `literal_secret_serialized`, with `source_type`, `field` and `pipeline_name`, so you can search for it in your logs. What counts as a credential is the list below.

### Credential fields per source

Each source declares the configuration keys that hold credentials (`secret_fields`):

| Source | Declared fields |
|---|---|
| `sql_source` | `connection_url` (only the password inside the URL) |
| `elastic_source` | `auth` |
| `s3_source` | `aws_secret_access_key` |
| `id_based_api_source` | `auth_token`, `headers` |
| custom source | whatever you list in `secret_fields` (see [Custom sources](../sources/custom-sources.md#credentials)) |

A declared field that holds a **mapping** (`id_based_api_source`'s `headers`) hides **every value**
in it except the headers that describe the request rather than who sends it: `Accept`,
`Accept-Encoding`, `Accept-Language`, `Cache-Control`, `Content-Encoding`, `Content-Language`,
`Content-Type` and `User-Agent` (in any case, `_` or `-`). So a literal `X-Key` header is hidden,
and logs the [literal-credential warning](#the-warning-for-literal-credentials); pass it as
`headers={"X-Key": secret("API_KEY")}`. (Only credential-named keys used to be hidden, so
`X-Key` was shown in every route returning the job, with no warning.)

Beyond those, any key whose name looks like a credential, at any depth, is treated as one: names containing `password`, `passwd`, `pwd`, `secret`, `token`, `api_key` / `api-key` / `apikey`, `authorization`, `credential`, `cookie` or `private_key`, and the exact names `auth`, `basic_auth` and `http_auth`. A dict under such a key (`auth={"user": ..., "pass": ...}`) has all its values hidden, whatever their keys. So is the password of any `scheme://user:password@host` string, and the value of a URL query parameter whose name looks like a credential (the names above, plus the exact names `key`, `sig`, `signature` and `code`): `https://api.example.com/x?api_key=abc&page=2` is shown as `https://api.example.com/x?api_key=***&page=2`.

### Testing a secret

`SourceFactory` (in `reflowfy.factories`) is what the manager uses to write a job's source and
what a worker uses to rebuild it, so a test can prove the value never travels and the worker reads
its own environment:

```python
# example: runs as-is
import json
import os

from reflowfy import SecretError, secret, sql_source
from reflowfy.factories import SourceFactory

os.environ["DOC_EVENTS_DB_URL"] = "postgresql://reader:s3cret@db/events"
source = sql_source(connection_url=secret("DOC_EVENTS_DB_URL"), query="SELECT 1")

descriptor = SourceFactory.serialize(source)  # what a job message carries
assert descriptor["config"]["connection_url"] == {"$secret": "DOC_EVENTS_DB_URL"}
assert "s3cret" not in json.dumps(descriptor)

os.environ["DOC_EVENTS_DB_URL"] = "postgresql://reader:other@db/events"  # the worker's value
rebuilt = SourceFactory.create(descriptor["type"], descriptor["config"])
assert rebuilt.config["connection_url"] == "postgresql://reader:other@db/events"

del os.environ["DOC_EVENTS_DB_URL"]
try:
    SourceFactory.create(descriptor["type"], descriptor["config"])
except SecretError:
    pass  # an unset variable fails the job, naming the variable
else:
    raise AssertionError("expected SecretError")
```

Through `reflowfy.testing.run_pipeline`, a missing variable does not raise: the result has
`ok == False` and the `SecretError` in `result.error`.

## Redaction in API responses

Every manager route that returns a job, execution, schedule or DLQ row (such as `/executions/{id}/jobs`, `/schedules` and `/dlq/jobs`) hides credentials in its `job_payload` and `runtime_params`. `/executions/{id}/jobs` and `/executions/{id}/stats` are served by the manager only; the public API does not have them:

- the source's declared credential fields, and any credential-named key at any depth, become `"***"`;
- a URL's password becomes `***` (`postgresql://app:***@db:5432/orders`), and so does a credential in its query (`?api_key=***`, `?sig=***`);
- a `secret()` reference is shown as `{"$secret": "ENV_NAME"}`, since the name is not a secret;
- passwords inside URLs, and credential values in their queries (`?api_key=***`), are also masked in the `error_message`, `error_traceback` (in `/executions/{id}/jobs` as in `/errors`), `hook_error` and `error` texts, since a driver or HTTP client error can quote the URL it used;
- the same goes for a job's `stats.error` and the `message` of each `error_history` entry in `/executions/{id}/jobs`. The worker now stores them masked, and rows stored before are masked when served.

Only URL passwords and credential values in URL queries are found in free text. A credential written any other way, such as `token=abc` in your own exception message, is **not** masked: keep credentials out of the messages you raise.

Redaction hides the credentials **inside** a job's `job_payload`, not the payload itself: the
records a job carries (a `PushPipeline`'s pushed records, a `mock_source`'s data) are returned
as they are, apart from credential-named keys in them.

Only the responses are redacted; the stored rows are unchanged. That is why `secret()` matters: redaction keeps a literal password out of API responses, but not out of the database or Kafka.

The same applies to run parameters: a credential passed as a parameter (`{"api_token": "..."}` in `/run`) is hidden in responses by its key name but stored with the execution. Prefer environment variables for credentials.

## Redaction in logs and output

- **Access logs.** The API and the manager mask, in each HTTP access log line, the value of a
  query parameter whose name looks like a credential (`token`, `password`, `api_key`, ..., and
  the short names `key`, `sig`, `signature` and `code`) and the password of any URL in a query
  value. A scalar pipeline parameter is a query parameter of
  its run route, so `?api_token=...` is logged as `?api_token=***`.
- **`console_destination`** masks credentials in the metadata (the job's runtime params) it
  prints.
- **A source's repr**, shown by `reflowfy test`, in logs and in tracebacks, masks the source's
  secret fields, credential-named keys, URL passwords and credential values in URL queries.
- **`reflowfy test`** masks credential-named parameters (`-p api_token=...`) and URL passwords
  everywhere it prints them: the parameter lines, the `-v` runtime params, start listings and
  `--json`.
- **Job errors and exceptions.** The worker's `Job failed` log line masks URL passwords in the
  error. Every logged exception does too: `error.message` and `error.stack_trace` in the JSON log,
  the traceback in the text log. As in the API, only URL passwords and credential query values
  are masked, not a credential written elsewhere in a message.
- **API errors.** When httpx refuses to build a request (an illegal header value, a bad URL), its
  message quotes the value, so `api_destination` and `id_based_api_source` name only the error
  type, and the health-check log withholds the message.

## Bearer token for the API and the manager

Set `REFLOWFY_API_TOKEN` to a non-blank value on **both** the API and the ReflowManager (the same value; the API sends it to the manager on every call). Every route then requires:

```http
Authorization: Bearer <token>
```

```bash
curl -X POST http://localhost:8000/pipelines/orders/run \
  -H "Authorization: Bearer $REFLOWFY_API_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{}'
```

- `/health` and `/metrics` stay open, so liveness/readiness probes and Prometheus keep working.
- CORS preflight (`OPTIONS`) requests pass. CORS on the API and the manager allows any origin but not credentials (cookies): the token is a header the caller sets, so a browser client sends it itself.
- Everything else answers `401` with `WWW-Authenticate: Bearer realm="reflowfy"`, the Swagger UI at `/docs` included.
- The OpenAPI document declares a bearer scheme, `bearerAuth`, so Swagger's **Authorize**
  button sends the token and generated clients know about it. `/docs` itself still needs the
  token when `REFLOWFY_API_TOKEN` is set.
- Each rejection is logged as `auth_rejected` with a `reason` of `missing` or `invalid`, never the token presented. At startup each service logs `auth_configured` saying whether authentication is on.
- Unset or empty, nothing changes: no authentication.

Workers serve no HTTP API and do not need the token.

If the manager refuses the API's token (the two hold different values, or only the manager has one), a run through the API answers `502` with "The manager refused the API's token (HTTP 401): set the same REFLOWFY_API_TOKEN on the API and the manager". No execution is created, so the answer carries no `execution_id`.

### Docker Compose

The scaffolded `docker-compose.yml` passes `REFLOWFY_API_TOKEN: ${REFLOWFY_API_TOKEN:-}` to both `api` and `reflow-manager`, so set it in the project's `.env`:

```bash
# .env
REFLOWFY_API_TOKEN=change-me-to-a-long-random-string
```

Pipeline secrets used with `secret()` go in the same file, and must be passed to the `reflow-manager` service (which also runs the jobs in local mode) by adding them to its `environment:`:

```yaml
  reflow-manager:
    environment:
      ORDERS_DB_URL: ${ORDERS_DB_URL}
```

See [Docker Compose](../deployment/docker-compose.md).

### Helm

The chart's `auth` values set the token on the API and the manager:

```yaml
auth:
  apiToken: ''              # stored in a chart-managed Secret named <release>-api-token
  existingSecret: ''        # or: the name of a Secret you created
  existingSecretKey: token  # key of the token in that Secret
```

`reflowfy deploy` sets them: `--api-token` (or `REFLOWFY_API_TOKEN` in `.env`; written to a temporary `0600` values file, never on helm's command line) or `--api-token-secret` (or `REFLOWFY_API_TOKEN_SECRET`), the name of a Secret you created:

```bash
kubectl create secret generic reflowfy-api-token --from-literal=token="$(openssl rand -hex 32)"
reflowfy deploy --api-token-secret reflowfy-api-token
```

Pass one on every deploy: a token set on the release by hand is reset by the next `reflowfy deploy`. With neither, both services run without authentication and the command warns that both Routes are open. See [Kubernetes](../deployment/kubernetes.md).

The chart has no setting for your pipelines' own variables (those read by `secret()`). Add them to the `<release>-reflow-manager` and `<release>-worker` deployments yourself, for example from a Kubernetes Secret.
