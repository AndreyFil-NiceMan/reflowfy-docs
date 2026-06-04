---
sidebar_position: 1
---

# AbstractPipeline

## Defining a Pipeline

Subclass `AbstractPipeline` and implement the four required methods:

```python
from reflowfy import AbstractPipeline, PipelineParameter
from sources.prod_elastic import prod_elastic
from destinations.prod_kafka import prod_kafka
from transformations.clean_names import clean_names
from transformations.uppercase import uppercase

class UserSyncPipeline(AbstractPipeline):
    name = "user_sync"           # unique identifier
    rate_limit = 50              # max jobs per second (optional)

    def define_parameters(self):
        return [
            PipelineParameter(name="env", required=True, choices=["dev", "prod"]),
            PipelineParameter(name="uppercase", param_type=bool, default=False),
        ]

    def define_source(self, runtime_params):
        return prod_elastic(base_query={"query": {"match": {"type": "user"}}})

    def define_transformations(self, records, runtime_params):
        transforms = [clean_names()]
        if runtime_params.get("uppercase"):
            transforms.append(uppercase())
        return transforms

    def define_destination(self, records, runtime_params):
        return prod_kafka()
```

## Auto-Registration

Your pipeline files should be placed in the `pipelines/` directory , 
Reflowfy will automatically register any pipeline in this directory.

The `reflowfy test` and `reflowfy run` commands auto-discover all files in your `pipelines/` directory.

## PipelineParameter

`PipelineParameter` describes what runtime values the pipeline accepts, returned from
`define_parameters()`. See [Pipeline Parameters](./pipeline-parameters) for the full
reference — fields, type coercion, validation rules, and how parameters surface in the API.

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

## Dry Run

dry_run is a default header parameter it gives you the ability to test without side effects — transformations run but the destination receives no data:

In reflowfy api, pick a pipeline and set `dry_run` to `true` to activate dry run mode.


## See Also

- [IdBasedPipeline](./id-based-pipeline) — for per-ID fan-out patterns
- [Execution Modes](/core-concepts/execution-modes) — local vs distributed
