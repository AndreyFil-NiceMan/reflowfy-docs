---
sidebar_position: 4
---

# Pipeline Parameters

A pipeline's parameters are the values a caller gives when starting a run: `env=prod`,
`day=2026-12-01`, a list of tenants. Declare them **once, as a typed dict**: Reflowfy derives the
validation, the defaults, the API route, Swagger and the CLI prompts from that declaration, and
every hook receives the values typed.

## Declaring parameters

Subclass `RuntimeParams` with `total=False` and pass it as the pipeline's type argument:

```python
from typing import List, Literal, Optional

from typing_extensions import Annotated, NotRequired, Required

from reflowfy import AbstractPipeline, Param, RuntimeParams, console_destination, mock_source


class OrdersParams(RuntimeParams, total=False):
    region: Required[Literal["eu", "us"]]                                    # required, fixed choices
    min_amount: Annotated[NotRequired[int], Param("Smallest order to keep", default=0)]
    tags: List[str]                                                          # optional list
    day: Optional[str]                                                       # optional string


class OrdersPipeline(AbstractPipeline[OrdersParams]):
    name = "orders"

    def define_source(self, runtime_params: OrdersParams):
        return mock_source([{"id": 1, "amount": 5}, {"id": 2, "amount": 50}])

    def define_transformations(self, records, runtime_params: OrdersParams):
        return []

    def define_destination(self, records, runtime_params: OrdersParams):
        return console_destination()
```

A required parameter with a description nests the two: `env: Required[Annotated[str, Param("Where to send")]]`. A day or a moment is a `str` with a [`format`](#dates-and-times).

`int | float` takes either number, and `int | str` (any union with `str`) takes both, reading text as text. What someone types is text, so its default must be text too: `Param(default="5")`. Another union, such as `int | list[int]`, is refused when the pipeline is loaded: nothing says how to read a typed value for it.

Every hook of `OrdersPipeline` receives an `OrdersParams`, so the type checker catches a misspelt
key (`runtime_params["min_amout"]`) or a wrong type.

## What each declaration means

| Declaration | Parameter |
|---|---|
| `x: str` (in a `total=False` dict) | optional string |
| `x: Required[int]` | required integer |
| `x: Literal["dev", "prod"]` | string restricted to those choices (a dropdown in Swagger, a menu in the CLI) |
| `x: Optional[float]` | optional number |
| `x: Annotated[NotRequired[bool], Param("Help text", default=False)]` | optional, with a description and a default |
| `x: date` | optional day, a `date` in the hooks ([Dates and times](#dates-and-times)) |
| `x: datetime` | optional moment, a `datetime` on the pipeline's clock in the hooks ([Dates and times](#dates-and-times)) |
| `x: Annotated[NotRequired[str], Param("Help text", format="date")]` | optional day, `2026-12-27` (see below) |
| `x: Annotated[str, Param(internal=True)]` | not a parameter: a key your code writes (see below) |

Supported types are `str`, `int`, `float`, `bool`, `date`, `datetime`, `list` and `dict` (`list[int]` counts as
`list`). A `bool` is not accepted as an `int`; an `int` is accepted as a `float`.

`Param(description, default=..., internal=False, format=None, timezone=None, text_format=None)`:

- `description` is shown in Swagger and the CLI prompt.
- `default` is a fixed value applied when the caller leaves the parameter out. It is not a
  callable: for a dynamic default (today's date), leave the key optional with no default and
  compute it in the hook: `str(runtime_params.get("day") or datetime.now(ZoneInfo("Asia/Jerusalem")).date())`, which is
  `2026-12-27` as a source takes it, for a `str` and for a `date` parameter.
  Not `date.today()`: the services' own clock is UTC, where it is still yesterday for the first
  two or three hours of a day in Israel.
- `internal=True` keeps the key out of the parameters (see below).
- `format` is `"date"` or `"datetime"`, for a `str` that is a day or a moment (see below).
- `timezone` is the time zone in which the hooks get a moment, and `text_format` how it is written
  there (see below).

A pipeline with no parameters of its own uses `AbstractPipeline[RuntimeParams]`. An unsubscripted
`AbstractPipeline` still works, with untyped hooks and no derived parameters.

## Dates and times

A day is a `date` and a moment is a `datetime`. Your hooks get the Python object, and count and
compare with it; whoever starts the run sends text, and picks it in a calendar in the web console.

### A moment

```python
from datetime import datetime, timedelta


class ChangedOrdersParams(RuntimeParams, total=False):
    since: Required[datetime]
    until: datetime


class ChangedOrders(AbstractPipeline[ChangedOrdersParams]):
    name = "changed_orders"
    timezone = "Asia/Jerusalem"  # the default

    def define_source(self, runtime_params: ChangedOrdersParams):
        since = runtime_params["since"]
        until = runtime_params.get("until") or since + timedelta(days=1)
        query = "SELECT * FROM orders WHERE updated_at >= {{ since }} AND updated_at < :until"
        return sql_source(DATABASE_URL, query, params={"until": until}, id_column="id")
    ...
```

`timezone` is set once, on the pipeline, for all its moments and its
[cron schedules](../../operations/scheduling.md#the-time-zone-of-a-schedule). Leave it out and it is
**Israel time**, `Asia/Jerusalem`. For another place write its name in the
[tz database](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones), or `"UTC"`.

| Sent | `runtime_params["since"]`, printed |
|---|---|
| `2026-12-27T15:30:00Z` | `2026-12-27T17:30:00+02:00` |
| `2026-07-01T12:00:00Z` | `2026-07-01T15:00:00+03:00` (summer time) |
| `2026-12-27T10:30:00-05:00` | `2026-12-27T17:30:00+02:00` |

- Whoever starts the run sends any time zone. A moment without one, `2026-12-27 17:30:00`, is
  refused before the run starts: Reflowfy never guesses it. Only
  [`reflowfy test`](../../cli/test.md#a-date-and-time) takes one, and reads it on the pipeline's clock.
- `since + timedelta(days=1)` is **24 real hours**. On the two nights a year the clock changes, 13:00
  becomes 12:00 or 14:00, so windows cut from a run leave no gap and send nothing twice.
- To print it your way: `f"{since:%d/%m/%Y %H:%M}"`. In another zone:
  `since.astimezone(ZoneInfo("UTC"))`.
- In a query, `params=` and every other setting of a source, the moment is its text,
  `2026-12-27T17:30:00+02:00`. PostgreSQL compares it rightly with a `timestamptz` column, and with a
  `timestamp` column as the time on your clock. For `elastic_source` it goes into the template as it is.
- A `datetime` that your own code makes needs a zone, and in a source's settings write it with
  `.isoformat()`.
- In a record write `str(since)`: an API or a message broker does not take a `datetime`.
- For a help text or a default add `Param`, with the default as text:
  `Annotated[datetime, Param("Updated from here", default="2026-01-01T00:00:00Z")]`.
- The last four points about [a day](#a-day) hold for a moment too: a step's own keys, template
  expressions, lists, and `internal=True` keys.
- The run's own page and `GET /executions/{id}` show what was sent.
- When you change a pipeline from text to `datetime`, jobs that still wait with text without a zone
  fail and name the parameter. With [duplicate protection](../../operations/deduplication.md), a record
  that holds the text counts as a new one if the text changes.

### A day

Annotate the parameter `date`, and every hook gets a `datetime.date`:

```python
from datetime import date, timedelta


class DailyParams(RuntimeParams, total=False):
    day: Required[date]


class DailyOrders(AbstractPipeline[DailyParams]):
    name = "daily_orders"

    def define_source(self, runtime_params: DailyParams):
        next_day = runtime_params["day"] + timedelta(days=1)
        query = "SELECT * FROM orders WHERE created_at >= {{ day }}::date AND created_at < :next_day"
        return sql_source(DATABASE_URL, query, params={"next_day": next_day}, id_column="id")
```

- Whoever starts the run sends `2026-12-27`. Anything else is refused before the run starts, and
  the web console shows a calendar.
- In a query, `params=` and every other setting of a source, the day is its text, `2026-12-27`. In
  PostgreSQL write `{{ day }}::date` before you count with it there.
- A source class of your own gets the date in its constructor when a hook or a step builds it, and
  the text when a worker rebuilds it from its `config`: take both.
- In a record write `str(day)` or `f"{day:%d/%m/%Y}"`: an API or a message broker does not take a
  `date`.
- For a help text or a default add `Param`, with the default as text:
  `Annotated[date, Param("Day to send", default="2026-01-01")]`.
- A step that keeps a date for later steps under a key of its own should store `str(day)`: with a
  date there, a job that its [record rate limit](./abstract-pipeline.md) holds back is
  not parked between its records and keeps its worker (with `record_rate_windowed_routing = True` it
  fails before it sends anything).
- Inside a template expression `day` is a date: write `{{ day.isoformat() | tojson }}` or
  `{{ day.isoformat()[:7] }}`, and compare `day.isoformat()` with text.
- A list of dates is not possible: take a `list[str]`. A key of your own, `Param(internal=True)`, is
  a `str` too, since what `define_source` writes there reaches the steps as text.

Upgrade the API, the manager and the workers before a pipeline uses it.

### As text

Pipelines written before `date` and `datetime` could be used take a day or a moment as text. They keep
working, and it is still the way to get exactly the characters that were sent. `format=` on a `str` parameter says that it is a day or a moment, and refuses any other text before
the run starts:

```python
class BackfillParams(RuntimeParams, total=False):
    from_day: Required[Annotated[str, Param("First day to send", format="date")]]
    to_day: Annotated[NotRequired[str], Param("Last day to send", format="date")]
    since: Annotated[NotRequired[str], Param("Updated from here", format="datetime")]
```

| `format` | The value | Refused |
|---|---|---|
| `"date"` | a day, `2026-12-27` | `27/12/2026`, `2026-02-30`, `20261227` |
| `"datetime"` | a moment to the second, with its time zone, as Elasticsearch writes it: `2026-12-27T15:30:00Z` or `2026-12-27T17:30:00+02:00`; a fraction of a second may follow | `2026-12-27`, `2026-12-27T15:30:00` (no zone), `now-1d` |

The hooks get the **text**, as it was sent, unless you name a
[time zone and a way to write it](#in-your-own-time-zone). In an Elasticsearch query it goes as
it is into the template, `{{ since }}`. In PostgreSQL write `{{ from_day }}::date` for a day and
`{{ since }}::timestamptz` for a moment: `::timestamp` drops the time zone without a word. In
Python, `date.fromisoformat(from_day)` and `datetime.fromisoformat(since.replace("Z", "+00:00"))`
read them (Python 3.10 does not know the `Z`). In a query string a `+` must be sent as `%2B`, so `Z` is simpler. An empty string is
no date: leave an optional one out.

Two days in the wrong order are yours to refuse, before the run exists:

```python
def validate_parameters(self, runtime_params: BackfillParams):
    errors = super().validate_parameters(runtime_params)
    first, last = runtime_params.get("from_day"), runtime_params.get("to_day")
    if not errors and first and last and last < first:
        errors.append(f"to_day {last} is before from_day {first}")
    return errors
```

For the whole of the last day in SQL, compare with the day after it:
`created_at < {{ to_day }}::date + 1`. A run, `reflowfy test` and `reflowfy.testing` all call
`validate_parameters`.

### In your own time zone

A moment is sent in any time zone, and the web console sends it in UTC, with a `Z`. For
a moment taken as text, `timezone=` on the parameter gives it to the hooks on the clock of the zone
you name (the pipeline's own `timezone` is not used for text):

```python
class BackfillParams(RuntimeParams, total=False):
    since: Annotated[
        NotRequired[str],
        Param("Updated from here", format="datetime", timezone="Asia/Jerusalem"),
    ]
```

| Sent | `runtime_params["since"]` |
|---|---|
| `2026-12-27T15:30:00Z` | `2026-12-27T17:30:00+02:00` |
| `2026-07-01T12:00:00Z` | `2026-07-01T15:00:00+03:00` (summer time) |
| `2026-12-27T10:30:00-05:00` | `2026-12-27T17:30:00+02:00` |

It is the same moment, so everything that reads the zone still finds the same records. Every hook,
query template and step gets this text, whether the run was started in the console, through the API,
by a schedule, by another pipeline, in `reflowfy test` or in `reflowfy.testing`. A default is
converted too. Whoever starts the run still sends any zone; a moment without one is refused as before,
except in [`reflowfy test`](../../cli/test.md#a-date-and-time).

Under the field, the web console's run form says what the pipeline gets, beside what is sent.

#### Written your way

A database column without a time zone, or an API that refuses `+02:00`, needs other text. Add
`text_format=`, in the codes of Python's `strftime`:

```python
SHOP_TIME = "%Y-%m-%d %H:%M:%S"


class ChangedOrdersParams(RuntimeParams, total=False):
    since: Required[
        Annotated[
            str,
            Param("From", format="datetime", timezone="Asia/Jerusalem", text_format=SHOP_TIME),
        ]
    ]


class ChangedOrders(AbstractPipeline[ChangedOrdersParams]):
    name = "changed_orders"

    def define_source(self, runtime_params: ChangedOrdersParams):
        query = "SELECT * FROM orders WHERE updated_at >= {{ since }}::timestamp"
        return sql_source(DATABASE_URL, query, id_column="id")
    ...
```

| `text_format` | For `2026-12-27T15:30:00Z` the hooks get |
|---|---|
| left out | `2026-12-27T17:30:00+02:00` |
| `"%Y-%m-%d %H:%M:%S"` | `2026-12-27 17:30:00` |
| `"%d/%m/%Y"` | `27/12/2026` |
| `"%Y-%m-%dT%H:%M:%S%z"` | `2026-12-27T17:30:00+0200` |

The codes are `%Y %m %d %H %M %S`, `%f` (six digits of a second), `%z` (the offset, without a colon)
and `%%`. Other text is written as it is, but a fixed `Z`, `+02:00` or `+02` at the end is refused, since it
would name another moment: write `%z`, or `timezone="UTC"` for a `Z`.

- What the format leaves out is lost: with `"%d/%m/%Y"` the 17:30 is.
- Whoever starts the run still sends a moment with its zone, `2026-12-27T15:30:00Z`. The pipeline's
  own text is refused, because it does not say which moment it means. So hand a moment to
  another pipeline with `timezone=` alone.
- In your own `validate_parameters`, give `super()` the params you got. Text you built anew from them
  is refused as a caller's.
- In the hour that comes twice when summer time ends, text without `%z` names two moments.
- Elasticsearch reads text without a zone as UTC: for `elastic_source` leave `text_format` out.

#### Good to know

- The name is one of the
  [tz database](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones), as `Asia/Jerusalem`
  or `UTC`. `Etc/GMT+2` is two hours *behind* UTC: use the name of a place. An unknown name stops
  the pipeline from registering.
- A moment that cannot be written is refused: the year 10000 there, or, where the offset is written, a
  year when it had seconds in it, as before 1918 in Jerusalem.
- The run's own page and `GET /executions/{id}` show what was sent. `GET /pipelines` names the zone and the
  text format.
- With [duplicate protection](../../operations/deduplication.md), a record that holds this text counts as a new one
  after you add or change `timezone=` or `text_format=`.
- Upgrade the API, the manager and the workers before a pipeline uses it. The zones come with the
  Python package `tzdata`, a new dependency: a private package mirror must carry it.

## Reading values

Read values with `.get()`, with a fallback for optional ones:

```python
def define_source(self, runtime_params: OrdersParams):
    region = runtime_params.get("region")               # validated against the choices
    floor = runtime_params.get("min_amount", 0)         # default already applied
    ...
```

Parameters are validated and defaulted before planning starts. A run with a missing required
parameter or a wrong type is rejected (`422` from the API, exit code 2 from the CLI) and nothing is
planned.

Two lenient spots to know about:

- An empty string satisfies a `Required[str]`. Check the value in your hook if empty must be
  refused.
- On the command line, a non-JSON value for a `list` parameter is accepted as a list of strings
  (`-p tags=abc` becomes `["abc"]`), while `/run` and `reflowfy.testing.run_pipeline` reject the
  same value (`Parameter 'tags' must be array, got str`). Pass lists as JSON everywhere.

## Keys your code writes

A typed dict is closed: a key your own code writes into `runtime_params` (in `define_source`, in a
transformation for a later step, or per job with `job(records, tenant=...)`) must be declared too,
or the type checker rejects the assignment. Mark it `internal=True` so it is not offered to callers:

```python
class EnrichParams(RuntimeParams, total=False):
    injected_by_source: Annotated[str, Param(internal=True)]   # written by define_source
    step1_count: Annotated[int, Param(internal=True)]          # written by a transformation


class EnrichPipeline(AbstractPipeline[EnrichParams]):
    name = "enrich"

    def define_source(self, runtime_params: EnrichParams):
        runtime_params["injected_by_source"] = "hello"         # reaches every job
        return mock_source([{"id": 1}])
    ...
```

A key `define_source` adds reaches every job of the execution; a transformation's key reaches the
later steps and `define_destination` of the same job.

## Reserved keys

Reflowfy adds its own keys to the same flat dict. They are all optional on `RuntimeParams`, so read
them with `.get()`:

| Key | Meaning |
|---|---|
| `execution_id` | The execution's ID. |
| `batch_id` | An identifier of the job's execution context (informational). |
| `pipeline_name` | The pipeline's `name`. |
| `created_at` | When the execution was created (ISO 8601 string). |
| `batch_number`, `total_batches` | The planning batch this job belongs to, 1-based, and how many there are. |
| `retry_count`, `is_retry` | How many automatic retries (`job_retry`) this job already used, and whether this run is one. |
| `records` | PushPipeline only: the whole pushed list. Seen only by `define_jobs`. |
| `pushed_records` | PushPipeline only: this job's share of the pushed records. |
| `skip_reason`, `skip_extra` | Set by Reflowfy when a hook raises `SkipJob`. |

The execution context is built per job, so `define_source` and `define_jobs` (which run while the
execution is being planned) do not see `execution_id`, `batch_number` and the like. Transformations
and `define_destination` see all of them. `reflowfy test` fills them too (batch 1 of 1, a first
attempt), so a hook that reads one behaves the same there.

Do not declare a parameter with a reserved name. The run route also reserves `mode`, `rate_limit`,
`record_rate_limit`, `run_reason` and `body`: a parameter with one of those names is refused when the routes are built.

## Where parameters show up

**HTTP API.** Each pipeline gets a typed run route, `POST /pipelines/[folder/]<name>/run`:

- scalar parameters (`str`, `int`, `float`, `bool`, and anything with choices) are **query
  parameters**;
- `list` and `dict` parameters (a PushPipeline's `records` included) go in the **JSON body**.

```bash
curl -X POST "http://localhost:8000/pipelines/orders/run?region=eu&min_amount=10" \
  -H "Content-Type: application/json" \
  -d '{"tags": ["vip", "new"]}'
```

`GET /pipelines` lists each pipeline's parameters with their type, format (`date` or `date-time`),
default, choices and description. A default that is or holds a credential (a `secret()` too) is shown as `***` (never a flag, a number or one of `choices`).

**CLI.** `reflowfy test` takes `-p key=value` (repeatable) and prompts for any missing required
parameter; parameters with choices are picked from a menu in a terminal. Values typed on the
command line are converted to the parameter's type: `true`/`yes`/`1`/`on` for a `bool`, numbers
for `int`/`float`, JSON for `list` and `dict` (`-p 'tax_rates={"eu": 0.2}'`). `--no-input` never
prompts. See [`reflowfy test`](../../cli/test.md).

## Declaring parameters by hand

`define_parameters()` returning a list of `PipelineParameter` still works, and always wins over the
derived list. Use it only for parameters computed at startup:

```python
from reflowfy import AbstractPipeline, PipelineParameter


class RegionPipeline(AbstractPipeline):
    name = "regions"

    def define_parameters(self):
        return [
            PipelineParameter(name="region", required=True, choices=load_regions()),
            PipelineParameter(name="limit", param_type=int, default=100,
                              description="Max rows"),
            PipelineParameter(name="from_day", format="date"),
        ]
```

| Field | Default | Description |
|---|---|---|
| `name` | required | Parameter key. |
| `description` | `""` | Shown in Swagger and the CLI. |
| `required` | `False` | Whether the caller must give it. |
| `param_type` | `str` | `str`, `int`, `float`, `bool`, `list` or `dict`. |
| `default` | `None` | Used when the parameter is left out. |
| `choices` | `None` | Allowed values. |
| `format` | `None` | `"date"` or `"datetime"`, for a `str` ([Dates and times](#dates-and-times)). |
| `timezone` | `None` | The zone the hooks get a `"datetime"` in ([In your own time zone](#in-your-own-time-zone)). |
| `text_format` | `None` | How it is written there ([Written your way](#written-your-way)). Needs `timezone`. |

## See also

- [AbstractPipeline](./abstract-pipeline.md): the hooks that receive `runtime_params`
- [PushPipeline](./push-pipeline.md): the built-in `records` parameter
- [Typed Records](./typed-records.md): typing the records as well as the params
