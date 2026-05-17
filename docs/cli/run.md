---
sidebar_position: 3
---

# reflowfy run

Start the full Reflowfy stack (API, ReflowManager, Workers, Kafka, PostgreSQL) using Docker Compose.

## Usage

```bash
reflowfy run [OPTIONS]
```

## Options

| Option | Description |
|---|---|
| `--build` | Rebuild Docker images before starting |
| `-d`, `--detach` | Run in background (detached mode) |

## Examples

```bash
# First-time start (build images)
reflowfy run --build

# Start in background
reflowfy run -d

# Start with rebuild in background
reflowfy run --build -d

# Stop the stack
docker compose down
```

## What Starts

| Service | Port | Description |
|---|---|---|
| API | 8000 | FastAPI entry point |
| ReflowManager | 8001 | Pipeline orchestrator |
| Kafka | 9092 | Job queue |
| PostgreSQL | 5432 | State storage |
| Workers | — | KEDA-autoscaled consumers |

## Trigger a Pipeline After Starting

```bash
curl -X POST http://localhost:8001/run \
  -H "Content-Type: application/json" \
  -d '{"pipeline_name": "my_pipeline", "runtime_params": {}}'
```
