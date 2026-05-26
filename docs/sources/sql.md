---
sidebar_position: 2
---

# SQL Source

:::caution Under Development
SQL Source is not yet available. This page documents the planned API and is about to change.
:::

The `SqlSource` fetches data from SQL databases using **ID-range or offset pagination**. Supports any database supported by SQLAlchemy (PostgreSQL, MySQL, SQLite, etc.).

## Import

```python
from reflowfy import sql_source
# or
from reflowfy.sources.sql import SqlSource
```

## Configuration

| Parameter | Type | Default | Description |
|---|---|---|---|
| `connection_url` | `str` | required | SQLAlchemy connection URL |
| `query` | `str` | required | SQL query (supports Jinja2) |
| `id_column` | `str` | `None` | Column for ID-range splitting |
| `time_column` | `str` | `None` | Column for time-window splitting |
| `batch_size` | `int` | `1000` | Records per job |

## Example

```python
from reflowfy import AbstractPipeline, sql_source, console_destination

class UsersPipeline(AbstractPipeline):
    name = "users_pipeline"

    def define_source(self, runtime_params):
        return sql_source(
            connection_url="postgresql://user:pass@localhost:5432/mydb",
            query="SELECT id, name, email FROM users WHERE active = true",
            id_column="id",
            batch_size=500,
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return console_destination()
```

## With Jinja2 Parameters

```python
from reflowfy import AbstractPipeline, sql_source, PipelineParameter

class FilteredUsersPipeline(AbstractPipeline):
    name = "filtered_users"

    def define_parameters(self):
        return [
            PipelineParameter(name="status", default="active"),
        ]

    def define_source(self, runtime_params):
        return sql_source(
            connection_url="postgresql://user:pass@localhost:5432/mydb",
            query="SELECT * FROM users WHERE status = '{{ status }}'",
            batch_size=1000,
        )
```

## Connection URL Formats

```
# PostgreSQL
postgresql://user:password@host:5432/database

# MySQL
mysql+pymysql://user:password@host:3306/database

# SQLite (local testing)
sqlite:///path/to/db.sqlite3
```
