---
sidebar_position: 4
---

# Pipeline Parameters

`PipelineParameter` declares the **typed runtime inputs** a pipeline accepts. You return a
list of them from `define_parameters()`, and at execution time the values are validated,
coerced, defaulted, and handed to your `define_*` methods as the `runtime_params` dict.

```python
from reflowfy import PipelineParameter
```

## Defining parameters

Return a list of `PipelineParameter` objects from `define_parameters()`:

```python
from reflowfy import AbstractPipeline, PipelineParameter

class UserSyncPipeline(AbstractPipeline):
    name = "user_sync"

    def define_parameters(self):
        return [
            PipelineParameter(name="env", required=True, choices=["dev", "prod"]),
            PipelineParameter(name="batch_size", param_type=int, default=100),
            PipelineParameter(name="uppercase", param_type=bool, default=False),
        ]

    def define_source(self, runtime_params):
        if runtime_params.get("env") == "prod":
            return prod_elastic()
        return mock_source()

    def define_transformations(self, records, runtime_params):
        return [uppercase()] if runtime_params.get("uppercase") else []

    def define_destination(self, records, runtime_params):
        return prod_kafka()
```

## Fields

| Field | Type | Default | Description |
|---|---|---|---|
| `name` | `str` | required | Parameter key — used in API requests and to read the value from `runtime_params` |
| `description` | `str` | `""` | Human-readable description (shown in the API docs) |
| `required` | `bool` | `False` | Whether the parameter must be provided |
| `param_type` | `type` | `str` | Expected Python type: `str`, `int`, `float`, `bool`, `list`, or `dict` |
| `default` | `Any` | `None` | Value used when the parameter is not provided |
| `choices` | `list` | `None` | Optional list of allowed values |

## Supported types and coercion

`param_type` accepts six Python types, each mapped to a JSON-schema-style name in the API:

| `param_type` | API type name | Notes |
|---|---|---|
| `str` | `string` | |
| `int` | `integer` | A `bool` is **not** accepted as an `int` |
| `float` | `number` | An `int` is accepted as a `float` |
| `bool` | `boolean` | |
| `list` | `array` | |
| `dict` | `object` | |

Because API inputs often arrive as strings, values are **coerced** to `param_type` before
use:

- **`bool`** — `"true"`, `"1"`, `"yes"`, `"on"` → `True`; `"false"`, `"0"`, `"no"`, `"off"` → `False`
- **`int` / `float`** — parsed from numeric strings
- **`list`** — parsed as JSON; if that fails, falls back to a comma-separated split (`"a,b,c"` → `["a", "b", "c"]`)
- **`dict`** — parsed as JSON

If coercion fails, the original value is kept and validation then reports the type error.

## Reading values in your pipeline

Every `define_*` method receives the resolved parameters as `runtime_params`. Read values
with `.get()` so optional parameters fall back cleanly:

```python
def define_source(self, runtime_params):
    env = runtime_params.get("env")            # validated against choices
    size = runtime_params.get("batch_size")    # already coerced to int, default 100
    ...
```

## See Also

- [AbstractPipeline](./abstract-pipeline) — the four `define_*` methods that consume `runtime_params`
- [IdBasedPipeline](./id-based-pipeline) — per-ID fan-out, parameters sent in the request body
- [Execution Modes](/core-concepts/execution-modes) — local vs distributed
