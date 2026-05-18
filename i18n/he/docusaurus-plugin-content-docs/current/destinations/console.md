---
sidebar_position: 3
---

# יעד Console

`ConsoleDestination` מדפיס רשומות ל-stdout. מיועד ל**בדיקות מקומיות וניפוי באגים** — אין צורך במערכות חיצוניות.

## ייבוא

```python
from reflowfy import console_destination
# or
from reflowfy.destinations.console import ConsoleDestination
```

## תצורה

| פרמטר | סוג | ברירת מחדל | תיאור |
|---|---|---|---|
| `pretty_print` | `bool` | `True` | הדפסת JSON מעוצבת |
| `max_records_display` | `int` | `10` | מספר רשומות מקסימלי להצגה (השאר מסוכמות) |

## דוגמה

```python
from reflowfy import AbstractPipeline, mock_source, console_destination

class TestPipeline(AbstractPipeline):
    name = "test_pipeline"

    def define_source(self, runtime_params):
        return mock_source(data=[
            {"id": 1, "name": "Alice", "active": True},
            {"id": 2, "name": "Bob", "active": False},
        ])

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return console_destination(pretty_print=True)
```

פלט:

```
================================================================================
📤 CONSOLE DESTINATION - Sending 2 records
================================================================================

Record 1:
{
  "id": 1,
  "name": "Alice",
  "active": true
}

Record 2:
{
  "id": 2,
  "name": "Bob",
  "active": false
}
```

## פלט קומפקטי

```python
console_destination(pretty_print=False, max_records_display=5)
```

## יעד לשימוש חוזר

```python
# destinations/dev_console.py
from reflowfy import destination, console_destination

@destination("dev_console")
def dev_console(**overrides):
    return console_destination(pretty_print=True, **overrides)
```
