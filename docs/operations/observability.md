---
sidebar_position: 6
---

# Observability

Every Reflowfy service (API, ReflowManager, worker) emits three signals, all configured through environment variables:

| Signal | Where it goes | Typical UI |
|--------|---------------|------------|
| Logs | stdout, and optionally your Elasticsearch | Kibana |
| Metrics | Prometheus `/metrics` | Grafana |
| Traces | OpenTelemetry (OTLP), for example Elastic APM | Kibana APM |

On top of that, every job stores its own statistics in its database row, so you can ask "what happened to this job?" after the logs have rotated.

## Logs

Logs are one ECS-shaped JSON object per line:

```json
{
  "@timestamp": "2026-12-14T09:12:03.512Z",
  "log.level": "INFO",
  "message": "Job 6f1c…: enrich skipped 3 records ('customer not found' x3)",
  "event.action": "records_skipped",
  "service.name": "worker",
  "service.environment": "production",
  "execution_id": "4b0e…",
  "job_id": "6f1c…",
  "pipeline_name": "orders_sync",
  "records_skipped": 3
}
```

Every line carries `@timestamp`, `log.level`, `message`, `service.name`, `service.version`, `service.environment` and `host.name`; in Kubernetes also `kubernetes.pod.name`, `kubernetes.namespace` and `kubernetes.node.name`. Inside a job, `execution_id`, `job_id` and `pipeline_name` are bound automatically, and with tracing on, `trace.id` and `span.id` (see [Traces](#traces)). A failure adds `error.type`, `error.message` and `error.stack_trace`.

**Filter on `event.action`, not on the message.** It is a stable snake_case name for what happened (`job_completed`, `job_failed`, `records_skipped`, ...).

### Logging from your own code

```python
from reflowfy import get_logger

logger = get_logger(__name__)


def define_destination(self, records, runtime_params):
    logger.info("Routing %d records", len(records), extra={"event": "orders_routed"})
    ...
```

- `get_logger(name)` returns the logger `reflowfy.<name>`, a child of the framework's logger, so your lines get its handlers and fields. In a pytest `caplog` filter use `logger.name`, not `__name__`.
- `extra=` fields are written to JSON log lines (`LOG_JSON=true`, the services' default). The plain-text format, which `reflowfy test` uses unless your shell sets `LOG_JSON`, shows only some of them: run `LOG_JSON=true reflowfy test ...` to see every field.
- Inside a job you do not need to pass `execution_id`, `job_id` or `pipeline_name`: they are already bound.
- Use `info` for decisions someone will ask about later ("why did nothing arrive?") and `debug` for volume.
- **Never log record contents or credentials.** Log counts.
- Do not name an `extra` key after an ECS object (`service`, `host`, `log`, `error`, ...). Such a key is moved to `labels.<key>`, because Elasticsearch would reject the line otherwise.
- Never log per record at high volume: log per job or per batch.

### Shipping logs to Elasticsearch

```bash
LOG_DESTINATION=elastic          # stdout (default) | elastic | both
ELASTIC_LOG_URL=https://your-es:9200
ELASTIC_LOG_USERNAME=elastic     # blank = no auth
ELASTIC_LOG_PASSWORD=your-password
ELASTIC_LOG_INDEX=reflowfy-logs  # daily index reflowfy-logs-YYYY.MM.DD
```

| Variable | Default | Description |
|----------|---------|-------------|
| `LOG_DESTINATION` | `stdout` | `stdout`, `elastic`, or `both`. `elastic` without `ELASTIC_LOG_URL` falls back to stdout, so logs are never lost silently. |
| `LOG_LEVEL` | `INFO` | Standard level name. |
| `LOG_JSON` | `true` | `false` prints text with the same context appended. |
| `ENVIRONMENT` | `local` | Sets `service.environment`; the Helm chart defaults it to `production`. |
| `ELASTIC_LOG_INDEX` | `reflowfy-logs` | Index prefix. |
| `ELASTIC_LOG_FLUSH_DOCS` | `2000` | Batch size of the shipper. |
| `ELASTIC_LOG_FLUSH_SECONDS` | `1` | Longest wait before a batch is shipped. |
| `ELASTIC_LOG_QUEUE_MAX` | `50000` | Lines buffered before the oldest are dropped. |
| `ELASTIC_LOG_VERIFY_CERTS`, `ELASTIC_LOG_CA_CERTS` | `false`, unset | TLS verification of the log cluster. |

The shipper batches on a background thread and never blocks job processing. If Elasticsearch is slow or down, lines are dropped oldest-first and counted in `reflowfy_logs_dropped_total`; a non-zero value means log loss, not job loss. `reflowfy test` ships its logs too (as `service.name: cli`) when `LOG_DESTINATION=elastic` is set.

### Links from the web console to Kibana

Set `KIBANA_URL` on the API (`KIBANA_URL` in `.env`, or `observability.kibanaUrl` in the Helm chart)
and the web console opens the logs in Kibana: **View logs in Kibana** on each run, and **View logs**
on each job, filtered by its execution and job. Discover shows those lines over the time it ran.
Leave it blank and the run has no link, and the job's button says how to set it.

The link needs a data view over `reflowfy-logs-*` whose **ID** is `reflowfy-logs`. When you create it
in Kibana, open the advanced settings and set *Custom data view ID* to `reflowfy-logs`. Include the
space in the address if you use one: `https://kibana.internal/s/ops`.

### Key log events

| `event.action` | Service | Meaning |
|----------------|---------|---------|
| `run_accepted`, `run_undeclared_params` | manager | A run was accepted; it passed params the pipeline does not declare. |
| `plan_start`, `plan_complete`, `plan_aborted`, `plan_abandoned` | manager | Planning progress and its end. |
| `dispatch_stalled` | manager | No progress for 10 minutes. |
| `lease_expired`, `orphaned_jobs_requeued` | manager | Jobs whose worker vanished. |
| `execution_finished` | manager | The run ended. |
| `execution_no_data`, `execution_no_records` | manager | The run completed with nothing from its source: no jobs planned, or every job fetched 0 records ([no data](./executions.md#a-source-with-no-data)). |
| `job_processing`, `job_completed`, `job_failed`, `job_empty` | worker | A job's lifecycle. |
| `job_dropped` | worker | Dropped by `SkipJob` (with `skip_reason`). |
| `records_skipped`, `record_skipped` | worker | Records dropped by `SkipRecord` (the second, per record, only when `extra=` was given). |
| `record_failed` | worker | A record a step failed on and set aside ([`on_error="keep"`](./failed-records.md)), with its `record_key`. |
| `failed_records_requeued` | manager | A run's failed records were put in new jobs. |
| `failed_records_held` | manager | **Retry failed records** left some waiting: they failed again in a retry that has not sent anything yet (`records`, `reopened`: the run is open again so that it can finish) |
| `failed_records_returned` | manager, worker | Such a job was cancelled before it sent anything: its records wait again. |
| `failed_records_deleted` | manager | The run ended, and the contents of the failed records that ran again and went well were deleted. |
| `failed_records_not_deleted` | manager | They could not be deleted; they go with the run (warning). |
| `records_deduplicated`, `job_deduplicated` | worker | Content deduplication dropped records. |
| `dedup_waiting` | worker | A job waits for a running job that holds some of its records ([overlapping runs](./deduplication.md#overlapping-runs)). |
| `step_blocks_event_loop` | worker, `reflowfy test` | The event loop stood still for a second or more in all (or half the step's own `timeout`) while an `async def` transformation ran, usually because it ran code that does not `await`, so the other records had to wait and may have timed out in its place (`transformation`, `blocked_seconds`). See [What `timeout` can stop](../core-concepts/per-record-and-async.md#what-timeout-can-stop). |
| `job_timed_out`, `worker_stuck_exit` | worker | A job ran past [`JOB_TIMEOUT_SECONDS`](./executions.md#job-time-limit); its code could not be stopped, so the worker exits. |
| `api_requests_retried` | worker | How many of a job's per-record requests were retried. |
| `job_payload_by_reference` | manager | A job too large for Kafka was [sent as a reference](../core-concepts/execution-modes.md). |
| `jobs_failed_with_run` | manager | The run was stopped by an error; `/retry-failed` continues it. |
| `job_redelivered`, `job_cancelled` | worker | A delivery skipped because the job was already claimed or cancelled. |
| `step_retry`, `job_retry_scheduled`, `job_retry_exhausted` | worker | [Retries](./retries.md). |
| `transform_declined` | worker | `should_apply_transformation` said no. |
| `ibm_mq_sent` (debug) | worker | An IBM MQ send finished: `messages` and `units` (units of work). |
| `records_routed`, `destination_optional_failed` | worker | Per-record destinations and `fan_out`. |
| `pipelines_started`, `pipeline_started`, `pipeline_start_failed` | worker / manager | [Chained runs](./chaining.md). |
| `hook_fired`, `hook_failed` | manager | Lifecycle hooks. |
| `schedule_trigger`, `schedule_paused`, `schedule_still_paused` | manager | [Schedules](./scheduling.md). |
| `auth_rejected` | API / manager | A request without a valid API token. |
| `job_lease_too_short` | manager / worker | The running lease is under 3 heartbeats. |
| `record_rate_paced`, `record_rate_stopped`, `record_rate_job_too_long` | worker | A job waited for its [record rate limit](./executions.md#records-per-minute); stopped because its run ended; would take too long at that rate. |
| `rate_limit_paced` | cli | A job of a `reflowfy test` run waited for the pipeline's jobs-per-minute [rate limit](../cli/test.md#rate-limits) (`record_rate_paced` is logged there too, for the record limit). |
| `record_rate_in_flight_capped`, `record_rate_in_flight_uncapped`, `record_rate_summary` | manager | A record-limited run's [in-flight cap](./executions.md#jobs-in-flight-under-a-record-limit) changed or was lifted; [what the limit did](./executions.md#what-the-limit-did-to-a-run) to a run, at its end. |
| `record_rate_plan_saved` | worker | The records of a job that will be [parked](./executions.md#long-jobs-park-between-slices) were saved (`plan_records`, `plan_bytes`, `transformed_per_slice`). A warning when more than 16 MiB of transformed records were saved. |
| `job_parked`, `job_resumed`, `record_rate_park_unavailable`, `parked_plan_missing` | worker | A long record-limited job [parked](./executions.md#long-jobs-park-between-slices) after a slice, was resumed, could not be parked (`reason`), or had a position but no saved records (run from the start). |
| `record_rate_db_error`, `record_rate_lookup_failed`, `record_rate_give_back_failed` | worker | The record bucket could not be read or written (waited out, sent at the planned rate, or unused tokens dropped). |
| `rate_limit_changed` | manager | A rate was [changed mid-run](./executions.md#changing-a-rate-mid-run). |
| `worker_registered`, `worker_stopped` | worker | A worker wrote its [presence row](#platform-health) when it connected; marked it stopped after draining. |
| `worker_heartbeat_failed`, `worker_heartbeat_restored`, `worker_stop_not_recorded` | worker | The presence row could not be written (logged once per outage; jobs go on), was written again, or could not be marked stopped. |
| `system_health_probe_failed` | manager | A part of `GET /system/health` (Postgres, Kafka, the worker rows) could not be checked; that part reads `down`. For Kafka the line and the part's `detail` name the topic and the consumer group asked about, so a refused login shows which permission is missing. |
| `live_feed_started`, `live_feed_stopped` | manager | The first console opened the [live updates](./executions.md#live-updates); the last one left. |
| `live_feed_failed` | manager | The executions could not be read, so every open stream was ended; consoles poll until they can open one again. |
| `live_stream_unavailable`, `live_stream_lost` | API | The manager gave no stream (a 502 to the caller); an open one broke off. |

## Metrics

`GET /metrics` on the API (`:8000`) and the manager (`:8001`); the worker runs a standalone exporter on `METRICS_PORT` (default `9100`). `/metrics` and `/health` stay open even when `REFLOWFY_API_TOKEN` is set.

| Metric | Type | Labels | Description |
|--------|------|--------|-------------|
| `reflowfy_jobs_processed_total` | counter | `pipeline`, `status` | Jobs by outcome (below). |
| `reflowfy_jobs_failed_total` | counter | `pipeline`, `error_type` | Final failures by exception class. |
| `reflowfy_job_processing_duration_seconds` | histogram | `pipeline` | Time per job. |
| `reflowfy_records_processed_total` | counter | `pipeline` | Records sent. |
| `reflowfy_records_skipped_total` | counter | `pipeline`, `transformation` | Records dropped with `SkipRecord`, an invalid `record_type`, or `on_error="skip"`. |
| `reflowfy_records_failed_total` | counter | `pipeline`, `transformation` | Records set aside with `on_error="keep"`. |
| `reflowfy_source_fetches_total` | counter | `pipeline`, `source` | Sources read by a pipeline's own code, inside a transformation or hook. |
| `reflowfy_records_deduplicated_total` | counter | `pipeline` | Records not sent because another job already sent them. |
| `reflowfy_step_retries_total` | counter | `pipeline`, `step` | Step retries inside jobs. |
| `reflowfy_record_rate_wait_seconds_total` | counter | `pipeline` | Seconds sends waited for the [record rate limit](./executions.md#records-per-minute). |
| `reflowfy_pipeline_starts_total` | counter | `pipeline`, `target`, `status` | Child runs: `requested`, `dropped`, `started`, `failed`. |
| `reflowfy_pipeline_executions_total` | counter | `pipeline`, `mode` | Executions started. |
| `reflowfy_executions_no_data_total` | counter | `pipeline`, `reason` | Executions that completed with no data from their source: `no_jobs` or `no_records`. |
| `reflowfy_active_workers` | gauge | | Worker running (1) or stopped (0). |
| `reflowfy_dlq_depth` | gauge | | Pending entries in the DLQ queue. |
| `reflowfy_live_streams` | gauge | | Open [live update](./executions.md#live-updates) streams on this manager. |
| `reflowfy_live_feed_read_seconds` | histogram | | Time of the one read a round that all of them share. |
| `reflowfy_logs_dropped_total` | counter | | Log lines the Elasticsearch shipper dropped. |

`status` values of `reflowfy_jobs_processed_total`:

| Status | Meaning |
|--------|---------|
| `completed` | Sent its records. |
| `failed` | Failed for good. |
| `skipped` | Dropped with `SkipJob` (stored as `completed` with 0 records). |
| `deduplicated` | Every record had already been sent. |
| `dedup_waiting` | Sent nothing and went back to the queue: a running job holds some of its records ([overlapping runs](./deduplication.md#overlapping-runs)). |
| `retry_scheduled` | Failed and will run again (`job_retry`). |
| `parked` | Sent a slice under its record rate limit and went back to the queue for the rest ([parking](./executions.md#long-jobs-park-between-slices)). |
| `redelivered` | A second delivery of a job already claimed; skipped. |
| `superseded` | Ran, but lost the job to another worker before saving its outcome. |
| `cancelled` | Its execution was cancelled before it ran. |
| `record_rate_stopped` | Its execution ended while it waited for its record rate limit: it stopped sending part way (stored as `cancelled`). |
| `lease_expired` | Its worker vanished too often (`JOB_MAX_ATTEMPTS`). |
| `invalid` | A Kafka message that is not a job. |

Labels are low-cardinality on purpose. Never put an id, a message or a record value in a label: ids belong in logs and traces.

To see them locally, the reflowfy repository has `deploy/observability/docker-compose.yml`: it starts Prometheus (`:9090`) and Grafana (`:3000`), with a provisioned **Reflowfy Overview** dashboard, beside a stack you run with `reflowfy run`.

## Platform health

`GET /system/health` (on the manager, and through the API with the token) says whether each part of the platform works, as `ok`, `degraded` or `down`. The top `status` is the worst part's.

```json
{
  "status": "degraded",
  "mode": "distributed",
  "components": [
    {"name": "manager", "status": "ok", "detail": "reflow-manager 1.4.0"},
    {"name": "postgres", "status": "ok", "detail": "31 of 200 connections · 1.2 ms"},
    {"name": "kafka", "status": "ok", "detail": "reflow.jobs lag 2,184 over 6 partitions",
     "lag": 2184, "partitions": [{"partition": 0, "lag": 0}, "..."]},
    {"name": "workers", "status": "degraded",
     "detail": "5 online · 3 busy · 1 stale · partition 5 held by no worker"}
  ],
  "workers": [{"hostname": "worker-7f9c", "status": "online", "partitions": [0],
               "current_job_id": "…", "job_outcomes": {"completed": 412, "failed": 3, "redelivered": 1}, "heartbeat_at": "…"}]
}
```

| Part | `degraded` / `down` when |
|------|--------------------------|
| `manager` | `degraded`: a background component (a scheduler, the start poller) failed to start; `down` while starting. |
| `postgres` | `degraded` at 90 % of `max_connections`; `down` when the round trip fails. |
| `kafka` (distributed) | `degraded`: the job topic has no partitions; `down`: not reached within 5 s. `lag` is how far the workers' group is behind, per partition. |
| `workers` (distributed) | `down`: no worker online; `degraded`: a partition of the job topic is held by no online worker, so its jobs wait. |

Each worker writes its own row every `WORKER_HEARTBEAT_SECONDS` (10): its partitions, the job in hand and its deliveries since it started, by outcome (`job_outcomes`: the `status` labels of `reflowfy_jobs_processed_total`, so a redelivered or superseded delivery is not counted as completed). A worker that missed three of its own beats is `stale` (killed, or it cannot reach Postgres); one that drained on SIGTERM is `stopped`. Stopped and stale workers are listed for an hour; their rows are deleted after a day. In local mode the manager runs the jobs, so there are no workers and no Kafka part.

The web console's **System** page shows this report, and its **Overview** strip shows each part.

## Job stats

Each job row has a `stats` JSON, returned by `GET /executions/{id}/jobs`:

| Field | Description |
|-------|-------------|
| `duration_seconds`, `start_time`, `end_time` | Timing. |
| `records_input`, `records_output` | Records fetched and sent. |
| `throughput_records_per_second` | Output rate. |
| `transformation_times` | Seconds per step. |
| `destination_write_time` | Seconds spent sending. |
| `timeline` | When each step of the job's last run began, how long it took, and which one failed. See [below](#timeline). |
| `records_skipped`, `record_skip_reasons` | Records dropped and why (`{"reason": count}`). |
| `records_failed` | Records [set aside](./failed-records.md) by `on_error="keep"`. |
| `steps` | What each step did: name, mode, records in and out, `duration_ms`, and `blocked_ms` when an `async def` step [blocked the event loop](../core-concepts/per-record-and-async.md#what-timeout-can-stop). |
| `skip_reason` | Why the job was dropped with `SkipJob`. |
| `records_deduplicated` | Records dropped by content deduplication. |
| `dedup_waits` | Times the job waited for another job's records, only when it did. |
| `error`, `error_type` | For a failed job: the message and the exception class. |
| `step_retries` | `{step: retries}`, only when a step retried. |
| `trace_id`, `trace_kept` | Only with [tracing](#traces) on: the job's trace, and whether it was exported. |
| `retry_count`, `error_history`, `retry_scheduled`, `retry_in_seconds` | Only for a pipeline with `job_retry`. |
| `destinations`, `destinations_failed_optional` | Only for a per-record destination or `fan_out`. |
| `source_fetches` | `{source: {calls, records, seconds}}`, only when the job's own code [read a source](../core-concepts/lookups.md). |
| `started_pipelines` | `{target: {runs, records}}`, only when the job started child runs. |
| `record_rate_limit`, `record_rate_tokens`, `record_rate_sends`, `record_rate_carried`, `record_rate_wait_seconds` | Only under a [record rate limit](./executions.md#records-per-minute): the rate, records paid for, paced sends, tokens from an earlier job's leftovers, seconds waited. `record_rate_stopped` when the run ended mid-send. `record_rate_parks` for a [parked](./executions.md#long-jobs-park-between-slices) job (and, while parked, `parked`, `records_left`, `resume_in_seconds`). |

### Timeline

`stats.timeline` lists the steps of a job in the order they ran, from the fetch to the send. Every job has it, with or without [tracing](#traces):

```json
[
  {"step": "source.fetch", "start_ms": 0.4, "duration_ms": 182.0, "records_out": 500},
  {"step": "transform clean", "start_ms": 182.9, "duration_ms": 41.3, "mode": "sync", "records_in": 500, "records_out": 498},
  {"step": "destination.health_check", "start_ms": 224.8, "duration_ms": 12.1},
  {"step": "destination.send", "start_ms": 237.0, "duration_ms": 30012.5, "failed": true}
]
```

The names are those of the job's [trace](#traces). `failed` marks the step that an error or `JOB_TIMEOUT_SECONDS` ended; the worker's `job_failed` log line has it as `failed_step`. An error raised outside a step, for example in `define_destination`, marks none, and the error message names the hook. A transformation with `"mode": "skipped"` did not run: `should_apply_transformation` declined it.

- A retried job shows its last run, and a [parked](./executions.md#long-jobs-park-between-slices) job its last delivery.
- At most 50 steps are kept, the last one always.
- It is not copied to the [run history](./history.md).

The rule throughout: a job that was dropped, deduplicated, skipped or retried never looks like an ordinary success, in logs, job stats **or** metrics.

## Traces

Tracing is off until you set an OTLP endpoint:

```bash
OTEL_EXPORTER_OTLP_ENDPOINT=http://apm-server:8200
OTEL_TRACES_SAMPLER=traceidratio  # without it, the next line is ignored
OTEL_TRACES_SAMPLER_ARG=0.1      # 10% of requests and jobs
```

Each job is a trace of its own. `process_job` holds a span for every step, in order:

```text
process_job
├── source.fetch
├── record_type.validate
├── transform <name>
├── route <destination>
├── dedup
├── destination.health_check
└── destination.send
    └── send KafkaDestination      (one per destination, with a fan-out or a per-record destination)
```

A step's retries are events on its span, and so are the records whose call raised (20 at most
per span; `SkipRecord`s are only counted). Spans carry counts, names and error types, never
record values, error messages, a `SkipJob`'s reason or credentials. A job stopped by a cancel is
not marked failed.

When you upgrade with tracing on, let the manager start on the new version before the workers: it
adds the `pipeline_starts.traceparent` column that a traced job's `start_pipeline` request is saved
with.

The run's planning is a `plan` span on the manager, in a trace of its own. Every job's
`process_job` **links** to it (the `traceparent` travels in the job's message), and the plan of
a run started with `start_pipeline` links to the job that asked for it. Requests to `/health` and
`/metrics` make no spans, and a request's span shows a credential in its query string, or a run's
reason, as `***`.

**Which jobs keep their trace** is decided when the job ends, so a failed job's trace is always
there. Set these where jobs run (the workers; the manager in local mode):

| Setting | Default | What it does |
|---|---|---|
| `REFLOWFY_TRACE_SAMPLE_RATIO` | what `OTEL_TRACES_SAMPLER` / `_ARG` say | The share of ordinary jobs whose trace is kept (`0` to `1`). |
| `REFLOWFY_TRACE_KEEP_ERRORS` | `true` | Keep every failed job's trace. |
| `REFLOWFY_TRACE_SLOW_JOB_SECONDS` | _(blank: off)_ | Also keep a job that ran at least this long. |
| `REFLOWFY_TRACE_STEPS` | `true` | A span per step; `false`: one span per job, without the steps' events. |
| `REFLOWFY_TRACE_MAX_BUFFERED_SPANS` | `500` | Spans held per job besides its steps (and as many failed ones again); the rest are dropped and counted on the job's span (`reflowfy.spans_dropped`). Above about 1500, raise the standard `OTEL_BSP_MAX_QUEUE_SIZE` (2048) with it: a kept job's spans are queued at once. |

The job's row says which trace is its own and whether it was kept: `trace_id` and `trace_kept`
in its `stats` (`GET /executions/{id}/jobs`); with `job_retry`, each `error_history` entry has the
`trace_id` of the run that failed. A process sends the spans it still holds when it
stops.

Every log line written inside a span carries its ECS `trace.id` and `span.id`, so in Kibana a line links to its trace and a trace to its lines. Nothing extra to install.

## Traces and metrics in ClickHouse

With [run history](./history.md) on, Reflowfy can keep the same spans, and the services' CPU,
memory and dropped log lines, in your ClickHouse. An OpenTelemetry collector writes them. It is off
by default.

On Kubernetes the chart runs the collector:

```yaml
telemetry:
  enabled: true          # needs analytics.enabled; leave observability.otel.endpoint blank
clickhouse:
  users:
    collector: reflowfy_collector   # blank: the writer
  collectorPassword: '…'            # or key collector-password in clickhouse.existingSecret
```

If you deploy with `helm template` (GitOps), create a Secret with the key `token` yourself and name
it in `telemetry.existingSecret`: the generated token would change on every render.
The services and the collector read the token when they start: after changing it, restart them all.

With Docker Compose, set these in `.env` and start both profiles:

```bash
ANALYTICS_ENABLED=true
TELEMETRY_ENABLED=true
OTEL_EXPORTER_OTLP_ENDPOINT=http://otel-collector:4318
OTLP_TOKEN=pick-a-token
```

```bash
docker compose --profile analytics --profile telemetry up -d
```

Then make the tables, with the same variables set:

```bash
TELEMETRY_ENABLED=true reflowfy analytics init
```

A collector user of its own needs these grants (the reader, `SELECT ON otel.*`):

```sql
GRANT INSERT ON otel.*, SELECT(TraceId, Timestamp) ON otel.otel_traces TO reflowfy_collector;
```

| Setting | Default | What it does |
|---|---|---|
| `TELEMETRY_ENABLED` | `false` | `analytics init` makes the tables; the manager reads them. |
| `TELEMETRY_DATABASE` | `otel` | Their database. |
| `TELEMETRY_RETENTION_DAYS` | `30` | How long they are kept; run `init` again after a change. |

`GET /analytics/jobs/{job_id}/trace` answers a job's spans, each with its parent, offset, duration,
attributes and events. `traces` lists the job's traces, the newest first: a failed run that was
retried is there too, asked for with `?trace_id=`. A job whose trace was not kept says so.
`GET /analytics/system?from=&to=` answers CPU (cores), memory and dropped log lines per process,
and the depth of the DLQ.

The web console draws both: a job's trace in the steps of the job's panel, and the CPU and memory
of every process over the last hour on the System page.

If ClickHouse is down for longer than the collector can retry, spans and metrics of that time are
lost. Run history is not: the manager copies it itself.
