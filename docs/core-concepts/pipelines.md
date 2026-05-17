---
sidebar_position: 1
---

# Pipelines

A pipeline connects a **source** to **transformations** to a **destination**. It is the top-level unit of work in Reflowfy.

## Defining a Pipeline

Subclass `AbstractPipeline` and implement the four required methods:

```python
from reflowfy import AbstractPipeline, PipelineParameter

class UserSyncPipeline(AbstractPipeline):
    name = "user_sync"           # unique identifier — triggers auto-registration
    rate_limit = 50              # max jobs per second (optional)

    def define_parameters(self):
        return [
            PipelineParameter(name="env", required=True, choices=["dev", "prod"]),
            PipelineParameter(name="uppercase", param_type=bool, default=False),
        ]

    def define_source(self, runtime_params):
        from sources.prod_elastic import prod_elastic
        return prod_elastic(base_query={"query": {"match": {"type": "user"}}})

    def define_transformations(self, records, runtime_params):
        from transformations.clean_names import clean_names
        transforms = [clean_names()]
        if runtime_params.get("uppercase"):
            from transformations.uppercase import uppercase
            transforms.append(uppercase())
        return transforms

    def define_destination(self, records, runtime_params):
        from destinations.prod_kafka import prod_kafka
        return prod_kafka()
```

## Auto-Registration

As soon as Python imports a file containing a class with `name = "..."`, the pipeline is registered. No manual registry calls needed.

The `reflowfy test` and `reflowfy run` commands auto-discover all files in your `pipelines/` directory.

## PipelineParameter

`PipelineParameter` describes what runtime values the pipeline accepts.

| Field | Type | Description |
|---|---|---|
| `name` | `str` | Parameter key used in API requests |
| `description` | `str` | Human-readable description |
| `required` | `bool` | Whether it must be provided (default: `False`) |
| `param_type` | `type` | Python type: `str`, `int`, `float`, `bool`, `list`, `dict` |
| `default` | `Any` | Default value if not provided |
| `choices` | `list` | Valid values (optional) |

## Rate Limiting

`rate_limit` controls how many jobs are dispatched per second to Kafka. Use it to protect downstream systems.

```python
class SlowPipeline(AbstractPipeline):
    name = "slow_pipeline"
    rate_limit = 5  # 5 jobs/second max
```

You can also make it dynamic:

```python
def define_rate_limit(self, runtime_params):
    return 5 if runtime_params.get("env") == "prod" else 100
```

## Cron Scheduling

Pipelines can be scheduled with a cron expression:

```python
class DailyReportPipeline(AbstractPipeline):
    name = "daily_report"
    schedule = "0 6 * * *"  # Every day at 6am UTC (5-field cron)
```

## Triggering via HTTP

```bash
curl -X POST http://localhost:8001/run \
  -H "Content-Type: application/json" \
  -d '{
    "pipeline_name": "user_sync",
    "runtime_params": {"env": "prod", "uppercase": true}
  }'
```

## Dry Run

Test without side effects — transformations run but the destination receives no data:

```bash
curl -X POST http://localhost:8001/run \
  -d '{"pipeline_name": "user_sync", "runtime_params": {}, "dry_run": true}'
```

## See Also

- [IdBasedPipeline](/id-based-pipeline/overview) — for per-ID fan-out patterns
- [Execution Modes](/core-concepts/execution-modes) — local vs distributed
