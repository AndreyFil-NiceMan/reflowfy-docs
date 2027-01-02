---
description: "Move a project to a new Reflowfy release: the package, the base image, a safe moment to deploy, and what to check afterwards."
---

# Upgrading

A new release reaches your services through the **base image**, and your own machine through the package.
Update both. The database needs no step of its own: the ReflowManager adds what is new when it starts.

## 1. Update the package

In your project:

```bash
uv lock --upgrade-package reflowfy
uv sync
uv run reflowfy --version
```

## 2. Load the base image

Download `reflowfy-base-<version>.tar.gz` from the GitHub Release, then:

```bash
docker load < reflowfy-base-<version>.tar.gz
```

If `REFLOWFY_BASE_IMAGE` in your `.env` names a version, change it to the new one.

## 3. Check your pipelines

```bash
uv run reflowfy validate
uv run pytest
```

A release may refuse a mistake that an older one let pass. `validate` names each one, with its file.

## 4. Let running jobs finish

Upgrade while no job is running. Pause your [schedules](../operations/scheduling.md), then wait for the
[executions](../operations/executions.md) to end, or pause them: the jobs in progress finish and no new
ones start.

:::warning Why it matters
All services restart together, and the manager adds the new database columns. A worker that finishes a job
before they exist cannot save its result. After a few tries it gives up, and the job runs again later, so
its records can be sent twice.
:::

## 5. Deploy

On a cluster:

```bash
uv run reflowfy build
uv run reflowfy deploy     # add --platform kubernetes outside OpenShift, or set DEPLOY_PLATFORM
uv run reflowfy check
```

With Docker Compose:

```bash
uv run reflowfy run --build -d
```

## 6. Check it, and go on

- `GET /health` on the API and on the manager answers with the new `version`.
- The **System** page of the [web console](../operations/web-console.md) lists the workers as online.
- Resume the schedules and executions you paused.
- With [run history](../operations/history.md) on, run `reflowfy analytics status`. If it says a version is
  not applied, run `reflowfy analytics init`. Until then nothing new is copied.

## Your project's files

An upgrade does not touch the files `reflowfy init` wrote. To get new parts of `docker-compose.yml` or
`.env`, make a fresh project beside yours and compare the two:

```bash
uv run reflowfy init ../compare --no-lock --agent none
diff docker-compose.yml ../compare/docker-compose.yml
```

## `per_record` on `api_destination` (after 1.4.1) {#per_record-on-api_destination}

After 1.4.1, `api_destination` has no `per_record` parameter: only `@destination(per_record=True)` says
that each record gets its own request. A pipeline that still writes it sends nothing: its jobs fail with
`api_destination: per_record= was removed` (error type `RemovedOption`), also in a decorated function with
`on_error="skip"`. `reflowfy validate` does not call `define_destination`, so
find the places yourself and run `reflowfy test` on those pipelines before you deploy:

```bash
grep -rnE -A12 "api_destination\(|ApiDestination\(" --include="*.py" . | grep "per_record"
```

Move the call into a decorated function and leave the parameter out:

```python
# Before
def define_destination(self, records, runtime_params):
    return api_destination(url="https://api.example.com/users/{id}", method="PUT", per_record=True)


# After (destination comes from reflowfy, like api_destination)
@destination(per_record=True)
def to_users(record, runtime_params):
    return api_destination(url="https://api.example.com/users/{id}", method="PUT")


def define_destination(self, records, runtime_params):
    return to_users
```

In a function that is decorated already, just leave the parameter out. The requests are the same (but
for `GET`, below), and [content deduplication](../operations/deduplication.md) still knows the
records that were already sent.

With content deduplication, `define_destination` is not called a second time with only the new records, as
for every decorated function. This matters only if it chooses by looking at `records`, or raises `SkipJob`.

A [saved fixture](../cli/test.md) names the destination, which is now your decorated function: replaying
an older one reports a change. Read it, then run `reflowfy test <pipeline> --fixture <name> --update-fixture`.

With `method="GET"` or `"HEAD"`, a request no longer has a body. It used to carry the record as JSON.
Send the values as [`params`](../destinations/api.md) instead; `body_field` with these methods is refused
with a `ValueError`, which `on_error="skip"` counts as a skipped record.

If you already have an `api_destination` **without** `per_record` in a decorated function, check two
things:

- **No `body`:** it sent an empty request and now sends the whole record. Write `body=None` to keep it
  empty.
- **Equal requests:** records with the same URL and the same body shared one request. Now each record
  sends its own.

`s3_destination(per_record=True)` is another parameter and stays.

## Upgrading to 1.4.1

Nothing to change. `reflowfy test` now takes [a date and time on the pipeline's clock](../cli/test.md#a-date-and-time).

## Upgrading to 1.4.0

Date parameters are Python [`date` and `datetime` objects](../core-concepts/pipelines/pipeline-parameters.md#dates-and-times),
and cron schedules run on the pipeline's own clock. The
[release notes](https://github.com/AndreyFil-NiceMan/reflowfy/releases/tag/1.4.0) have the full list.

- **Every cron schedule moves from UTC to Israel time**, or to the `timezone` its pipeline names. `0 6 * * *` starts at
  06:00 in Israel, two or three hours earlier than before. Set `timezone = "UTC"` on a pipeline to keep its times. Read
  [what happens on the day of the upgrade](../operations/scheduling.md#the-time-zone-of-a-schedule) first: a schedule
  you resume after its new time has passed starts on the next day.
- **A scheduled pipeline that calls `date.today()`** gets the day in UTC, which before 02:00 or 03:00 in Israel is
  yesterday. Use `datetime.now(ZoneInfo("Asia/Jerusalem")).date()`.
- **An attribute `timezone` of your own** on a pipeline with a schedule must be a zone's name, or the pipeline does not
  load.
- **`croniter` 6.2.0 or newer** is required. A private package mirror must carry it.
- **A parameter declared as `list[date]`, `list[datetime]` or `dict[str, date]`** stops its pipeline from loading. Take a
  `list[str]`.
- **Upgrade the API, the manager and the workers before a pipeline uses `date` or `datetime` parameters.** An older one
  cannot load such a pipeline.

## Upgrading to 1.3.5

A small release: a date and time parameter can come
[in your own time zone](../core-concepts/pipelines/pipeline-parameters.md#in-your-own-time-zone). The
[release notes](https://github.com/AndreyFil-NiceMan/reflowfy/releases/tag/1.3.5) have the full list.

- **New Python package `tzdata`** (time zone names, data only). A private package mirror must carry it.
- **Upgrade the API, the manager and the workers before a pipeline uses `timezone=` or `text_format=`.**
  An older one cannot load such a pipeline.

## Upgrading to 1.3.4

A small release for the [web console](../operations/web-console.md), with nothing to change before you deploy it. The
[release notes](https://github.com/AndreyFil-NiceMan/reflowfy/releases/tag/1.3.4) have the full list.

- **Enter in a list or object parameter of the run form** adds a line. It used to go to the next step.

## Upgrading to 1.3.3

A small release. The [release notes](https://github.com/AndreyFil-NiceMan/reflowfy/releases/tag/1.3.3) have the
full list.

- **`--save-fixture`, `--fixture` and `--update-fixture` of [`reflowfy test`](../cli/test.md) take a name.** A bare
  value without `.json` (`--save-fixture out.txt`) used to be a file in the current folder and is a name now. Write
  `./out.txt` for the file.
- **With your own `kafka.groupId`**, the chart now gives it to the manager too, so its health report asks about the
  right group. If you set `KAFKA_GROUP_ID` in `reflowManager.extraEnv` for this, you can remove it.

## Upgrading to 1.3.2

The number is small, but several things change. The
[release notes](https://github.com/AndreyFil-NiceMan/reflowfy/releases/tag/1.3.2) have the full list.

**Can stop a pipeline or a deploy**

- **Three packages are no longer installed with Reflowfy**: `python-multipart`, `structlog` and `tenacity`. If
  your project imports one, add it to your own `pyproject.toml`.
- **The separate charts `reflowfy-api`, `reflowfy-reflow-manager` and `reflowfy-worker`** are no longer in the
  package, and neither are its top-level `Dockerfile.base` and `docker-compose.yml`. `reflowfy deploy` uses the
  one chart `reflowfy`, as before. If you install one of the three yourself, move to that chart.
- **`BaseSource.get_runtime_parameters()` is removed.** Nothing in Reflowfy called it. If your code does,
  list the names yourself.
- **`nameOverride` and `fullnameOverride`** did nothing, and the chart now refuses them. Delete them from your
  values file.
- **Pods no longer get a Kubernetes API token.** If a pipeline or an injected sidecar calls the Kubernetes API,
  set `automountServiceAccountToken: true` under each service that needs it: `worker`, and `reflowManager`
  for sources and hooks.
- **The manager and the workers do not start with a `RECORD_RATE_PARK_SECONDS` that is not a number.** They
  used to run with 30.
- **`kafka_destination` waits for every in-sync replica** (`acks="all"`). It used to wait for the partition's
  leader alone, so records could be lost when that broker died. A topic with fewer replicas in sync than its
  `min.insync.replicas` now fails the job, and sending to a topic with replicas can take longer. `acks=1` brings the
  old behaviour back. See [Replicas](../destinations/kafka.md#replicas).

**Can change what you see or parse**

- **`size` inside an Elasticsearch `base_query` is ignored**, with a warning. It used to fail every job, except in
  a composite aggregation, where `size: 0` works as before without a warning, and in a query with its own
  `search_after`. A query meant as "the top 10" (`size: 10`) now reads and sends **every** matching document:
  the source's own [`size`](../sources/elasticsearch.md) is only the page size.
- **An API that answers with a text or a number in place of the list** now fails the job when the source has no
  `response_key`. It used to complete with no records.
- **Starting a run through the API (`POST /pipelines/<name>/run`) answers `502`** when something other than
  the manager answers at the manager's address. It used to be a `422`.
- **The CLI takes `.env` from the nearest folder above** when the current one has none. Check that no other
  project's `.env` lies there.
- **Stricter tests.** With `reflowfy.testing`, a mocked `aiohttp` answer with an empty body and no JSON type
  raises `ContentTypeError` in `json()`, as the real client does, and `record_fixture` refuses a parameter the
  pipeline does not declare. A dry run (`reflowfy test --dry-run`, `run_pipeline(send=False)`) also builds the
  one request of a batch `api_destination`: a body that is not JSON (a `datetime`, a `UUID`, `NaN`) or an
  invalid URL together with `params` now fails it with `Invalid request`. An optional destination of a `fan_out` only gives a warning.
- **`reflowfy test` refuses what a run refuses.** It calls the pipeline's `validate_parameters` and exits with
  code 2 on what that refuses. With `--dry-run` it fails when the pipeline has a `record_rate_limit` and its destination
  sends a job in one request (`api_destination` without `per_record`), as every job of the real run did.
- **`reflowfy new pipeline` writes to the folder that `PIPELINE_MODULE` names.** It used to write to
  `src/pipelines/` always. If your `.env` sets it, change `PIPELINE_MODULE: pipelines` in your
  `docker-compose.yml` too.
- **`reflowfy init` exits with code 1** when it cannot write a file.
- **The failed records of all runs together take at most 1 GiB.** Past it, a job with failed records fails whole.
  [`FAILED_RECORDS_MAX_MB`](../operations/failed-records.md) on the workers changes the limit.
- **Failures in the run history** count every attempt that `job_retry` ran again, so the numbers of the web
  console's Errors page go up.
- **A list typed into the web console's run form** sends an item that reads as a number as a number, also between
  words. Put quotes around it to send text.
- **Took** in the web console counts from when a run started, not from when it was asked for. So does
  `sort=duration` of `GET /executions/page`.

## Upgrading to 1.3.1

The [release notes](https://github.com/AndreyFil-NiceMan/reflowfy/releases/tag/1.3.1) have the full list.

**Can break a pipeline or an install**

- **`record_key` is now a pipeline setting.** A pipeline that already has an attribute of that name must rename
  it, or set it to the name of a field of the record.
- **`sniffio` is a new dependency.** If you install from a package mirror of your own, add it there.
- **Deploy 1.3.1 before a pipeline uses `on_error="keep"`.** An older worker cannot load such a pipeline. See
  [Failed records](../operations/failed-records.md).

**Can change what you see or parse**

- **The reason a record was skipped** shows `***` in place of a password or token in a URL.
- **`sql_source` leaves the bound values out of error texts.** `hide_parameters=False` brings them back.
- **A `timeout` on a class that extends a decorated async batch step** is now enforced. It was ignored.

**Good to know**

- The first `reflowfy deploy` of 1.3.1 restarts the ReflowManager pod once.

## Upgrading to 1.3.0

The [release notes](https://github.com/AndreyFil-NiceMan/reflowfy/releases/tag/1.3.0) have the full list.

**Can break a pipeline**

- **[Archaeologist](../operations/web-console.md) pushes plain values**, `[2838, 2839]`, where 1.2.1 pushed an
  object per ID, `[{"order_id": 2838}, …]`. A pipeline that reads `record["order_id"]` must use `record`
  itself, and one with `dedup_key = "order_id"` needs a function there. Only runs started from
  Archaeologist are affected.

**Can change what you see or parse**

- **Archaeologist lists only the sources of your `sources/` folder**, no longer the pipelines. If the list is
  empty, move the source into a function there and annotate it `-> BaseSource`.
- **The number in a record's error message counts from 1**: "record 2 of 3", which was "index 1 of 3".
- **`run_path` of `GET /pipelines` can be null**, for a pipeline whose parameter has a name the run route uses.
- **`reflowfy build` and `run --build` stop after 20 seconds** when Docker does not respond. They used to wait
  forever.

**Good to know**

- **The [web console](../operations/web-console.md) has a new look.** Pipelines, runs and schedules open in
  a panel at the side instead of a page of their own. Old links still work.

## Upgrading to 1.2.1

The number is small, but several things change. The
[release notes](https://github.com/AndreyFil-NiceMan/reflowfy/releases/tag/1.2.1) have the full list.

**Can stop a pipeline or a deploy**

- **Parameter types.** A union without `str`, other than `int | float`, is refused, so its pipeline does not
  register. A union with `str` needs a text default.
- **Whole records given as IDs** to `elastic_source` or `id_based_api_source` are refused. Read the ID out:
  see [Records from another pipeline](../core-concepts/pipelines/push-pipeline.md#records-from-another-pipeline).
- **The chart refuses a setting it does not know.** If you run `helm` with a values file of your own, a
  misspelled or removed name in it now stops the upgrade and is named.
- **Variables you added with `kubectl set env`** must be removed once before you move them to `extraEnv`.
  See [Kubernetes](kubernetes.md#your-pipelines-environment-variables).
- **`run_reason`** is now taken by a pipeline's run route (the [reason for a run](../operations/executions.md)).
  A pipeline that declares a parameter of that name gets no route until you rename the parameter.

**Can send records again**

- **Duplicate protection.** With `enable_duplicate_records = False`, records of the last 24 hours can be sent once
  more to destinations with a token, and to Kafka ones with producer settings. See
  [Deduplication](../operations/deduplication.md).

**Good to know**

- **[Archaeologist](../operations/web-console.md)** is on by default: anyone who can open the console can see ID
  values from the Elasticsearch your project logs in to. `ARCHAEOLOGIST_ENABLED=false` on the manager turns it off.
- **`rate_limit` of `start_pipeline` and `pipeline_destination`** is now followed. It was ignored, and the
  child run went at its pipeline's own limit.
- **The database keeps its disk.** `reflowfy deploy` reads the size it has and passes it on, so a release
  first installed with 1.1.16 or earlier can be upgraded again. See
  [deploy](../cli/deploy.md#database).
- **Chart settings go in [`deploy/values.yaml`](../cli/deploy.md#your-own-chart-settings).** `init` writes it
  in a new project; in yours, create it when you need one. It beats `.env`.

## Upgrading to 1.2.0

- **The [web console](../operations/web-console.md)** is served at `/ui` on the API. If your API has no
  token, set `REFLOWFY_API_TOKEN`.
- **Run history and telemetry** are new and off. To use them with Docker Compose, copy the `clickhouse` and
  `otel-collector` services and their settings from a fresh `docker-compose.yml`, and copy
  `otel-collector.yaml`. `reflowfy deploy` needs no file of yours: it has them in its chart.
