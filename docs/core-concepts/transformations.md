---
sidebar_position: 4
---

# Transformations

A transformation is a **batch processing step** applied to records between source and destination. Transformations run in order — each receives the output of the previous one.

## Defining a Transformation

Use the `@transformation` decorator. The function receives `records` and `runtime_params`, modifies the list, and returns it:

```python
# transformations/enrich_records.py
from reflowfy import transformation

@transformation("enrich_records")
def enrich_records(records, runtime_params):
    execution_id = runtime_params.get("execution_id", "")
    for record in records:
        record["_execution_id"] = execution_id
        record["_processed"] = True
    return records
```

Use inside `define_transformations()` by calling the function (returns the transformation instance):

```python
from transformations.enrich_records import enrich_records

def define_transformations(self, records, runtime_params):
    return [enrich_records()]
```

## Chaining Transformations

Return a list — each transformation receives the output of the previous one:

```python
# transformations/tag_category.py
from reflowfy import transformation

@transformation("tag_category")
def tag_category(records, runtime_params):
    for record in records:
        record["_category"] = "even" if record.get("id", 0) % 2 == 0 else "odd"
    return records
```

```python
def define_transformations(self, records, runtime_params):
    return [enrich_records(), tag_category()]
```

## Conditional Transformations

Apply transformations based on runtime params or record content:

```python
def define_transformations(self, records, runtime_params):
    transforms = [enrich_records()]
    if runtime_params.get("tag_categories"):
        transforms.append(tag_category())
    return transforms
```

## Runtime Context in Transformations

`runtime_params` contains both user-supplied params and execution metadata injected by Reflowfy:

| Key | Description |
|---|---|
| `execution_id` | Unique ID for this pipeline run |
| `batch_id` | Shared batch ID for all jobs in the execution |
| `pipeline_name` | Name of the running pipeline |
| `created_at` | ISO timestamp when the execution was created |
| `current_ids` | List of IDs for the current job (IdBasedPipeline only) |

Transformations can also write into `runtime_params` to pass data to subsequent transformations in the same job:

```python
@transformation("step1")
def step1(records, runtime_params):
    runtime_params["step1_count"] = len(records)  # readable by step2
    for record in records:
        record["_step1"] = True
    return records

@transformation("step2")
def step2(records, runtime_params):
    count = runtime_params.get("step1_count", 0)  # written by step1
    for record in records:
        record["_total"] = count
    return records
```

## Transformation Order

Transformations run in the order returned by `define_transformations()`. Each transformation's output is the next one's input. If a transformation returns an empty list, subsequent transformations receive an empty list.
