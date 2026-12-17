---
sidebar_position: 2
---

# Quick Start

Scaffold a project, run its sample pipeline in your terminal, test it with pytest, then run it on
the local Docker stack.

## 1. Create a project

```bash
reflowfy init my_project
cd my_project
```

This writes a [uv](https://docs.astral.sh/uv/) project (`pyproject.toml` and `uv.lock`), your
code under `src/`, starter tests, the Dockerfiles and `docker-compose.yml`, a `.env`, and the
context for coding agents. See [Project Structure](project-structure.md) for every file.

```
my_project/
├── src/
│   ├── pipelines/my_pipeline.py      ← sample pipeline
│   ├── sources/  destinations/  transformations/  queries/
├── tests/test_my_pipeline.py          ← starter tests
├── pyproject.toml  uv.lock
├── Dockerfile.api  Dockerfile.reflow-manager  Dockerfile.worker
├── docker-compose.yml
├── .env
└── AGENTS.md  CLAUDE.md  .claude/skills/reflowfy/
```

## 2. Look at the sample pipeline

`src/pipelines/my_pipeline.py` reads generated users from a mock source, keeps the active ones,
upper-cases their names, tags each record with the execution id and prints them. Its docstring
says how to try it. Trimmed (comments, docstrings and the bodies of two steps left out), the
file reads:

```python
from typing import Any, Dict

from reflowfy import AbstractPipeline, BaseTransformation, Records, RuntimeParams, get_logger
from reflowfy.destinations.console import console_destination
from reflowfy.sources.mock import generate_sample_data, mock_source

logger = get_logger(__name__)


class UppercaseNames(BaseTransformation):
    name = "uppercase_names"
    ...                                   # upper-cases data.first_name and data.last_name


class FilterActiveUsers(BaseTransformation):
    name = "filter_active_users"

    def apply(self, records: Records, runtime_params: Dict[str, Any]) -> Records:
        return [r for r in records if r["data"].get("active", False)]


class AddProcessingInfo(BaseTransformation):
    name = "add_processing_info"
    ...                                   # adds _processed_by and _execution_id to each record


SAMPLE_DATA = generate_sample_data(count=500)


class SimpleTestParams(RuntimeParams, total=False):
    """The parameters this pipeline accepts (none yet)."""


class SimpleTestPipeline(AbstractPipeline[SimpleTestParams]):
    name = "my_pipeline"                  # the --name you gave reflowfy init
    rate_limit = 600                      # jobs per minute

    def define_source(self, runtime_params: SimpleTestParams):
        return mock_source(data=SAMPLE_DATA, batch_size=10)  # 10 records per job

    def define_destination(self, records: Records, runtime_params: SimpleTestParams):
        return console_destination(pretty_print=True, max_records_display=10)

    def define_transformations(self, records: Records, runtime_params: SimpleTestParams):
        return [FilterActiveUsers(), UppercaseNames(), AddProcessingInfo()]
```

There is no registration call: any class with a `name` under `src/pipelines/` is discovered
when a service (or the CLI) starts.

The scaffold writes its steps as `BaseTransformation` subclasses. A plain function with
`@transformation` does the same with less code; see
[Transformations](../core-concepts/transformations.md).

This is a trimmed view of the scaffolded file, not a second pipeline to add. If you copy it into
a new file of the same project, give it a new pipeline `name` and new transformation names:
the scaffold already defines `my_pipeline`, `filter_active_users`, `uppercase_names` and
`add_processing_info`. Two transformations with one name make the second file fail to load, and
two pipelines with one name leave the second ignored.
[`reflowfy validate`](../cli/validate.md) shows such a clash:

```bash
reflowfy validate
```

## 3. Run it in your terminal (no Docker)

```bash
reflowfy test my_pipeline --dry-run -l 5
```

```
╭────────────────────────────────────────────╮
│ 🧪 Testing my_pipeline                     │
╰────────────────────────────────────────────╯

No parameters needed for this pipeline.

⚙️  Params: {}
📊 Record limit: 5
...
Fetching records (limit=5)...
✓ Fetched 5 records
  ✓ filter_active_users  5 → 4 records  (-1)
  ✓ uppercase_names  4 → 4 records  (±0)
  ✓ add_processing_info  4 → 4 records  (±0)

📋 Sample output (3 of 4 records):
  Record 1:
    {
      "data": {
        "id": 2,
        "first_name": "FRANK",
        ...
        "active": true
      },
      "_processed_by": "reflowfy",
      "_execution_id": "3e6a9749-…"
    }
  ...

🏜️  Dry run — skipped destination send

✅ Test complete: 4 records processed
```

`reflowfy test` runs the pipeline through the same per-job code a worker uses. It reads the
**real** source; `--dry-run` only skips the send. It exits non-zero on failure, so it can gate
CI. See [`reflowfy test`](../cli/test.md).

## 4. Test it with pytest (offline)

The starter test runs the pipeline on records you give it, with no network:

```bash
uv add --dev "reflowfy[test]"
uv run pytest
```

```python
from reflowfy.testing import assert_ok, run_pipeline


def test_pipeline_end_to_end():
    result = run_pipeline(
        "my_pipeline",
        records=[
            {"id": 1, "first_name": "ada", "last_name": "lovelace", "active": True},
            {"id": 2, "first_name": "alan", "last_name": "turing", "active": False},
        ],
    )
    assert_ok(result)
    assert len(result.sent) == 1
    assert result.sent[0]["data"]["first_name"] == "ADA"
```

More in [Testing pipelines](../testing/testing-pipelines.md).

## 5. Run the local stack (Docker)

Load the Reflowfy base image once (see [Installation](installation.md#the-base-image-for-docker-builds)),
then:

```bash
reflowfy run --build -d
```

This starts PostgreSQL, pgAdmin, the ReflowManager (in `local` mode: jobs run in the manager
process, no Kafka) and the API. Open the Swagger UI at
[http://localhost:8000/docs](http://localhost:8000/docs), or call the pipeline's route:

```bash
curl -X POST "http://localhost:8000/pipelines/my_pipeline/run"
```

```json
{
  "execution_id": "4f1c…",
  "pipeline_name": "my_pipeline",
  "mode": "local",
  "rate_limit": null,
  "status": {"state": "pending", "...": "..."}
}
```

:::tip The run's mode
Without `?mode=`, a run uses the manager's `EXECUTION_MODE`. The scaffolded Compose stack has no
Kafka and no workers and sets it to `local`. The answer's `mode` is the mode the manager used.
On that stack `?mode=distributed` answers 422: its `KAFKA_BOOTSTRAP_SERVERS` is the placeholder
`ignored:9092`, so the message says to run with `mode=local` or set Kafka and start workers.
:::

Follow the execution:

```bash
curl http://localhost:8000/executions/<execution_id>/status
curl http://localhost:8001/executions/<execution_id>/stats   # the manager: job counts, errors
docker compose logs -f reflow-manager                         # the console destination prints here
```

## Next steps

- [Project Structure](project-structure.md): what each file is for.
- [Pipeline basics](../core-concepts/pipelines/pipeline-basics.md): the full pipeline API.
- [Sources](../sources/elasticsearch.md): connect to real data.
- [Kubernetes](../deployment/kubernetes.md): deploy with Kafka and autoscaled workers.
