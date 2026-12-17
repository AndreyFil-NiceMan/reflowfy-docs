---
sidebar_position: 2
---

# SQL Source

`sql_source` runs a SQL query against any database SQLAlchemy supports (PostgreSQL, MySQL, SQLite...). With `id_column` the run is cut into id ranges that workers read in parallel; without it the run is one job.

## Import

```python
from reflowfy import sql_source
```

## Configuration

| Parameter | Type | Default | Description |
|---|---|---|---|
| `connection_url` | `str` | required | SQLAlchemy URL. Pass it as `secret("ENV")` to keep the password out of job messages |
| `query` | `str` | required | The query. A template: `{{ value }}` is a bound parameter, `{{ name \| ident }}` an identifier |
| `id_column` | `str` | `None` | Integer column to cut the run into id ranges. Must be a plain identifier and hold integers. Use the column's name as the query returns it: a table prefix (`o.id`) raises `SqlTemplateError`; alias the column in the `SELECT` instead |
| `batch_size` | `int` | `1000` | Width of each id range (ids, not rows), or rows per job when very sparse ids switch planning to `row_number` (see below). An int of 1 or more, else `ValueError`. A template (`"{{ size }}"`) is checked when it is resolved: it must render to a whole number such as `500` |
| `params` | `dict` | `None` | Values for hand-written `:name` binds in the query |
| `retry` | `RetryConfig` | `None` | Retry a failed fetch inside the job. See [Retries](../operations/retries.md) |
| `**engine_kwargs` | | | Passed to `sqlalchemy.create_engine` (`pool_pre_ping=True` is set unless you override it) |

Each row becomes one record, `{"data": {column: value, ...}}`.

**Column values arrive as JSON types.** A fetched record is made JSON-safe before any step sees it, and a value that is not a JSON type becomes its `str()`. A `date` arrives as `"2026-01-02"`, a `datetime` as `"2026-01-02 03:04:00"` (a space, not `T`), and a PostgreSQL `NUMERIC`/`DECIMAL` as a string such as `"12.50"`. Declare those fields as `str` in a [record type](../core-concepts/pipelines/typed-records.md), since `amount: float` would reject every row. Alternatively, cast in the query (`amount::float8`, `to_char(issued_on, 'YYYY-MM-DD')`) or convert in a step.

`batch_size` counts ids, not rows, in the usual `range` planning. When very sparse ids switch planning to `row_number` (below), it counts rows per job instead. For jobs of an exact row count in every case, plan them yourself with `define_jobs`.

`time_column` is accepted but not used: time windows are not planned, and setting it logs the warning `sql_time_column_unused`. Cut by `id_column`, or plan the jobs yourself with `define_jobs` (see [Sources](../core-concepts/sources.md#owning-the-cut-define_jobs)).

## Example

```python
from reflowfy import AbstractPipeline, RuntimeParams, console_destination, secret, sql_source


class UsersPipeline(AbstractPipeline[RuntimeParams]):
    name = "users_pipeline"

    def define_source(self, runtime_params: RuntimeParams):
        return sql_source(
            connection_url=secret("USERS_DB_URL"),
            query="SELECT id, name, email FROM users WHERE active = true",
            id_column="id",
            batch_size=500,
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return console_destination()
```

## How a run is cut into jobs

- **With `id_column`**, the manager runs `SELECT MIN(id), MAX(id), COUNT(id)` over your query and plans one job per range `[lo, lo + batch_size)` up to the maximum. Each job runs your query wrapped in `WHERE id >= :lo AND id < :hi`. `batch_size` is a range width, so sparse ids give smaller jobs (and a range with no rows is a job that reads nothing). An empty result plans no jobs.
- **Very sparse ids.** When fixed steps of `batch_size` would make far more ranges than the row count needs (ids 1 and 1 000 000 000 would make a million ranges, nearly all empty), the ranges are cut at every `batch_size`-th row instead, read with `ROW_NUMBER()`. Then `batch_size` counts rows per job, not ids. Rows sharing an id stay in one range, so a job can hold a few more. This needs a database with window functions (PostgreSQL, SQLite 3.25+, MySQL 8). The info log `sql_windows_planned` says how many ranges were planned and the method, `range` or `row_number`.
- **Rows whose id is NULL** fall in no range, so one extra job reads them (`WHERE id IS NULL`), logged as `sql_null_ids_planned` with the row count. Older versions read them in no job.
- **`id_column` must hold integers.** A value that is not an integer raises `ValueError` naming the column (not the value). Leave `id_column` off to read the result in one job.
- **Without `id_column`**, the run is one job that reads the whole result. The manager first checks that the query returns at least one row, so an empty result plans no jobs.

Planning reads no rows beyond that. One trailing `;` in the query is dropped so it can be wrapped, also when a `-- comment` follows it (`ORDER BY id; -- nightly`).

## Query templates: values are bound

Templates are filled from the run's parameters, defaults applied: `{{ day }}` reads `runtime_params["day"]`, so declare it in the params TypedDict. Every `{{ expr }}` in the query becomes a **bind parameter**: its value is sent to the database beside the SQL, never pasted into it. That makes the template safe against SQL injection, and it means a value is written **unquoted**:

Compare typed values in a way your database understands. `d >= {{ day }}::timestamp` below is PostgreSQL. On a database that stores dates as ISO text (SQLite), compare the string directly: `issued_on >= {{ since }}`.

```python
from typing import List

from typing_extensions import Annotated, NotRequired

from reflowfy import AbstractPipeline, Param, RuntimeParams, console_destination, secret, sql_source


class EventsParams(RuntimeParams, total=False):
    day: Annotated[NotRequired[str], Param("first day, YYYY-MM-DD", default="2026-01-01")]
    kinds: Annotated[NotRequired[List[str]], Param("event kinds", default=["click", "view"])]
    table: Annotated[NotRequired[str], Param("table to read", default="events")]


class EventsPipeline(AbstractPipeline[EventsParams]):
    name = "events"

    def define_source(self, runtime_params: EventsParams):
        return sql_source(
            connection_url=secret("EVENTS_DB_URL"),
            query="""
                SELECT * FROM {{ table | ident }}
                WHERE created_at >= {{ day }}::timestamp
                  AND kind IN {{ kinds }}
            """,
            id_column="id",
            batch_size=10_000,
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return console_destination()
```

| You write | What it means |
|---|---|
| `x = {{ value }}` | A bound value |
| `d >= {{ day }}::timestamp` | A bound value with a cast |
| `id IN {{ ids }}` or `id IN ({{ ids }})` | A list or tuple becomes an expanding bind: one parameter per item |
| `name LIKE '%' \|\| {{ q }} \|\| '%'` | Build a string around a value in SQL, or build the whole string in the parameter |
| `FROM {{ table \| ident }}` | An identifier (table, column, schema), spliced in after validation: only `[A-Za-z_][A-Za-z0-9_.]*` is accepted |
| `-- {{ x }}` | A value inside a comment is dropped |

The template is checked before anything runs, and these raise `SqlTemplateError` (exported from `reflowfy`):

- a value inside a string literal: `'{{ x }}'`, or inside a PostgreSQL dollar-quoted string (`$$ … $$`, `$tag$ … $tag$`). The quoted form was removed; write `{{ x }}` unquoted;
- a plain `{{ x }}` in identifier position: after `FROM`, `JOIN`, `INTO`, `UPDATE`, `TABLE`, `BY` or `AS`, next to a `.`, or inside `"..."`. Use `{{ x | ident }}`. A `FROM` that takes a value is not an identifier position: `EXTRACT(YEAR FROM {{ ts }})`, `SUBSTRING(s FROM {{ n }})`, `TRIM(BOTH 'x' FROM {{ s }})` (also `OVERLAY`, `POSITION`) and `a IS [NOT] DISTINCT FROM {{ x }}` bind the value;
- an empty list or tuple (`IN {{ ids }}` with `ids=[]`): `IN ()` is not valid SQL. Guard the clause, `{% if ids %} AND id IN {{ ids }} {% endif %}`;
- a dict or set value, which no database binds as one value. Pass a scalar, a date, or a list of them;
- a parameter the query uses but the run does not set;
- an `| ident` value that is not an identifier.

Error messages show the template as `{{ … }}`, never the value. For an `| ident` value that is not an identifier, the message gives the value's type and length only.

:::caution Behaviour change
Older versions substituted template values as text, so `'{{ status }}'` was the documented style. Such queries now raise `SqlTemplateError`: remove the quotes, and add `| ident` to any template that names a table or column.
:::

## Hand-written binds: `params=`

You can also write SQLAlchemy `:name` binds yourself and pass their values in `params`. A list or tuple value is an expanding bind here too:

```python
sql_source(
    connection_url=secret("ORDERS_DB_URL"),
    query="SELECT * FROM orders WHERE region = :region AND status IN :statuses",
    params={"region": "eu", "statuses": ["paid", "shipped"]},
)
```

Don't name a parameter `reflowfy_p0`, `reflowfy_p1`...: those names are taken by template values.

Every bound value travels with each job, so a worker runs exactly the statement the manager planned, without needing the run's parameters again.

## Queries in files

Keep long queries in the project's `queries/` folder and load them with `self.load_query(...)`; they are templates like an inline query:

```python
def define_source(self, runtime_params):
    return sql_source(connection_url=secret("EVENTS_DB_URL"), query=self.load_query("events_by_day.sql"))
```

## Connection URL formats

```text
# PostgreSQL
postgresql://user:password@host:5432/database

# MySQL
mysql+pymysql://user:password@host:3306/database

# SQLite (local testing)
sqlite:///path/to/db.sqlite3
```

PostgreSQL works out of the box (`psycopg2` ships with Reflowfy); for other databases add their driver (`pymysql`...) to your project. In API responses the password in a connection URL is shown as `***`; see [Secrets and API auth](../core-concepts/secrets-and-auth.md).

## Errors and health check

A failed query raises `SourceError` (retried by `retry=` and by `job_retry` by default); a bad template raises `SqlTemplateError`, which is never retried. This holds at planning too: a missing table or a wrong password while the manager plans the jobs is a `SourceError`, not SQLAlchemy's own error. `health_check()` runs `SELECT 1`.

Error messages leave out the values bound to the statement. SQLAlchemy's `[parameters: ...]` list is removed, a value PostgreSQL could not parse is shown as `"…"`, and PostgreSQL's `LINE n:` context line (which repeats part of the statement, values included) is removed too. This holds for a job's `error_message` and its `error_traceback`, as served by `/executions/{id}/errors` and `/jobs`. So neither holds an id or an email from your `WHERE` clause.

A `bytea` (binary) column is serialized like a `bytes` value (`b'...'`), the same on every run. It used to be a memory address that changed each run, so the bytes were lost and content dedup saw a new record every time.
