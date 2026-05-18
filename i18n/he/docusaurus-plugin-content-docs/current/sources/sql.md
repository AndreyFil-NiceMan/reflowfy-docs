---
sidebar_position: 2
---

# מקור SQL

`SqlSource` שולף נתונים ממסדי נתונים SQL באמצעות **דפדוף לפי טווח מזהה או הזזה (offset)**. תומך בכל מסד נתונים הנתמך על ידי SQLAlchemy (PostgreSQL, MySQL, SQLite, וכד').

## ייבוא

```python
from reflowfy import sql_source
# or
from reflowfy.sources.sql import SqlSource
```

## תצורה

| פרמטר | סוג | ברירת מחדל | תיאור |
|---|---|---|---|
| `connection_url` | `str` | required | כתובת חיבור SQLAlchemy |
| `query` | `str` | required | שאילתת SQL (תומכת ב-Jinja2) |
| `id_column` | `str` | `None` | עמודה לפיצול לפי טווח מזהה |
| `time_column` | `str` | `None` | עמודה לפיצול לפי חלון זמן |
| `batch_size` | `int` | `1000` | רשומות לכל משימה |

## דוגמה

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

## עם פרמטרי Jinja2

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

## פורמטי כתובת חיבור

```
# PostgreSQL
postgresql://user:password@host:5432/database

# MySQL
mysql+pymysql://user:password@host:3306/database

# SQLite (local testing)
sqlite:///path/to/db.sqlite3
```
