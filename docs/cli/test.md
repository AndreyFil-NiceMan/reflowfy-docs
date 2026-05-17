---
sidebar_position: 7
---

# reflowfy test

Run a pipeline locally in single-process mode without Kafka, Docker, or any external services (other than the pipeline's own source/destination).

## Usage

```bash
reflowfy test PIPELINE_NAME [--params JSON] [--dry-run] [--limit N]
```

## Arguments & Options

| Argument/Option | Description |
|---|---|
| `PIPELINE_NAME` | Name of the pipeline to run (must match `name` attribute) |
| `--params JSON` | JSON string of runtime parameters |
| `--dry-run` | Run transformations without sending to destination |
| `--limit N` | Limit source to N records (for quick testing) |

## Examples

```bash
# Run with no parameters
reflowfy test my_pipeline

# Run with parameters
reflowfy test user_sync --params '{"env": "dev", "uppercase": true}'

# Dry run (no destination output)
reflowfy test my_pipeline --dry-run

# Limit to first 100 records
reflowfy test my_pipeline --limit 100

# Combine options
reflowfy test filtered_logs --params '{"level": "ERROR"}' --limit 50
```

## How It Works

`reflowfy test` runs the pipeline in **local mode**:

1. Discovers and registers all pipelines in your `pipelines/` directory
2. Calls `define_source().fetch(runtime_params, limit=N)` — returns records directly
3. Applies transformations in order
4. Calls `define_destination().send(records)` (unless `--dry-run`)
5. Prints results to terminal

No Kafka, no Docker, no PostgreSQL needed.

## Testing IdBasedPipeline

Pass `ids` in `--params`:

```bash
reflowfy test user_records --params '{"ids": [1, 2, 3]}'
```
