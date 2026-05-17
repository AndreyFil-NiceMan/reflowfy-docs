---
sidebar_position: 4
---

# Transformations

A transformation is a **batch processing step** applied to records between source and destination. Transformations run in order — each receives the output of the previous one.

## Defining a Transformation

Subclass `BaseTransformation` and implement `apply()`:

```python
from reflowfy.transformations.base import BaseTransformation

class UppercaseNames(BaseTransformation):
    name = "uppercase_names"

    def apply(self, records, runtime_params):
        for record in records:
            if "name" in record:
                record["name"] = record["name"].upper()
        return records
```

## Reusable Transformations with `@transformation`

Use the decorator for factory functions:

```python
# transformations/clean_names.py
from reflowfy import transformation
from reflowfy.transformations.base import BaseTransformation

class CleanNamesTransformation(BaseTransformation):
    name = "clean_names"

    def apply(self, records, runtime_params):
        for r in records:
            if "name" in r:
                r["name"] = r["name"].strip().title()
        return records

@transformation("clean_names")
def clean_names(**overrides):
    return CleanNamesTransformation(**overrides)
```

Use inside `define_transformations()`:

```python
def define_transformations(self, records, runtime_params):
    return [clean_names()]
```

## Conditional Transformations

Apply transformations based on runtime params or record content:

```python
def define_transformations(self, records, runtime_params):
    transforms = [clean_names()]
    if runtime_params.get("uppercase"):
        transforms.append(uppercase_names())
    if len(records) > 5000:
        transforms.append(chunk_large_payloads())
    return transforms
```

## Runtime Context in `apply()`

The `runtime_params` dict passed to `apply()` contains both user-supplied params and execution metadata:

| Key | Description |
|---|---|
| `execution_id` | Unique ID for this pipeline run |
| `batch_id` | ID of the current job/batch |
| `pipeline_name` | Name of the running pipeline |
| `dry_run` | `True` if this is a dry run |

## Transformation Order

Transformations run in the order returned by `define_transformations()`. Each transformation's output is the next one's input. If a transformation returns an empty list, subsequent transformations receive an empty list.
