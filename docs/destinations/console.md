---
sidebar_position: 3
---

# Console Destination

The `ConsoleDestination` prints records to stdout. It is designed for **local testing and debugging** — no external systems required.

## Import

```python
from reflowfy import console_destination
# or
from reflowfy.destinations.console import ConsoleDestination
```

## Configuration

| Parameter | Type | Default | Description |
|---|---|---|---|
| `pretty_print` | `bool` | `True` | Pretty-print JSON output |
| `max_records_display` | `int` | `10` | Max records to display (rest summarized) |

## Example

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

Output:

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

## Compact Output

```python
console_destination(pretty_print=False, max_records_display=5)
```

## Reusable Destination

```python
# destinations/dev_console.py
from reflowfy import destination, console_destination

@destination("dev_console")
def dev_console(**overrides):
    return console_destination(pretty_print=True, **overrides)
```
