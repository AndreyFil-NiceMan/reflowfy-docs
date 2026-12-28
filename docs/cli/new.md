---
sidebar_position: 2
---

# reflowfy new

Scaffold a pipeline, or a reusable source, destination or transformation, in the current
project. Run it from the project root (the folder that holds `src/`). Anywhere else it writes nothing,
says where the project is, and exits with code 1.

## Usage

```bash
reflowfy new pipeline NAME [--push]
reflowfy new source NAME
reflowfy new destination NAME
reflowfy new transformation NAME
```

`NAME` must be a Python identifier (letters, digits and underscores, not starting with a digit)
and not a keyword: it becomes a module and a function or pipeline name. An invalid name exits
with code 2 and writes nothing. An existing file is never overwritten (exit code 1).

## Subcommands

| Subcommand | Creates | Location |
|---|---|---|
| `pipeline NAME` | An `AbstractPipeline` with a params TypedDict, and its test | `src/pipelines/NAME.py`, `tests/test_NAME.py` |
| `pipeline NAME --push` | A `PushPipeline` (records are pushed to it), and its test | `src/pipelines/NAME.py`, `tests/test_NAME.py` |
| `source NAME` | A plain function returning a configured source | `src/sources/NAME.py` |
| `destination NAME` | A plain function returning a configured destination | `src/destinations/NAME.py` |
| `transformation NAME` | A `@transformation` function | `src/transformations/NAME.py` |

### `new pipeline`

With [`PIPELINE_MODULE`](../getting-started/configuration.md) set, in `.env` or the shell, the file goes
where the services look for it: `etl.flows` gives `src/etl/flows/NAME.py`. Its test then sets
`PIPELINE_MODULE` itself, because pytest does not read `.env`.

The stack of [`reflowfy run`](./run.md) takes the setting from `.env` too. A project made with 1.3.1 or
older has `PIPELINE_MODULE: pipelines` in its `docker-compose.yml`, for the manager and the API: change it
there. On a cluster set `reflowManager.pipelineModule` in `deploy/values.yaml`.

The class is named after `NAME` in CamelCase with `Pipeline` appended
(`user_sync` → `UserSyncPipeline`), with a `UserSyncPipelineParams(RuntimeParams, total=False)`
for its parameters. Its hooks are stubs for you to fill in; the comments show the
`define_jobs` alternative to `define_source`. Each hook has `@override`, so a type checker
reports a misspelled one (see [Type checking](./init.md#type-checking)).

With `--push` the class is a `PushPipeline` with `records_per_job = 100`: its records arrive as
`{"records": [...]}` in the `/run` body, or from another pipeline's `start_pipeline` /
`pipeline_destination`. See [PushPipeline](../core-concepts/pipelines/push-pipeline.md).

The test file runs the pipeline on a sample record with `reflowfy.testing.run_pipeline`. Until you
write the hooks it is an expected failure (`xfail`); after that it is an ordinary test, with nothing
to remove. Any other error fails it from the start. An existing `tests/test_NAME.py` is left alone.

### `new source` / `new destination`

Reusable connector configurations are plain functions, with no decorator and no registry:

```python
# src/sources/production_elastic.py (generated, then edited)
from typing import Any

from reflowfy import BaseSource, elastic_source


def production_elastic(**overrides: Any) -> BaseSource:
    return elastic_source(url="https://es.internal:9200", index="logs-*", **overrides)
```

Use it from any pipeline:

```python
from sources.production_elastic import production_elastic

def define_source(self, runtime_params):
    return production_elastic(index="orders-*")
```

### `new transformation`

```python
# src/transformations/flatten_json.py (generated)
from typing import Any, Dict

from reflowfy import Records, transformation


@transformation
def flatten_json(records: Records, runtime_params: Dict[str, Any]) -> Records:
    return records
```

List it bare in `define_transformations`: `return [flatten_json]`. For one record at a time,
use `@transformation(per_record=True)`; see
[Per-record and async steps](../core-concepts/per-record-and-async.md).

## Examples

```bash
reflowfy new pipeline user_sync
# ✅ Created pipeline: src/pipelines/user_sync.py
# ✅ Created test: tests/test_user_sync.py  (run: uv run pytest)

reflowfy new pipeline enrich_orders --push

reflowfy new source production_elastic
reflowfy new destination data_warehouse
reflowfy new transformation flatten_json
```
