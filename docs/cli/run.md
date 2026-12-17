---
sidebar_position: 3
---

# reflowfy run

Start the local development stack with Docker Compose: PostgreSQL, pgAdmin, the ReflowManager
and the API, from your project's `docker-compose.yml`.

## Usage

```bash
reflowfy run [--build] [--detach]
```

Run it from the project root. It is `docker compose up` (and, with `--build`,
`docker compose build --no-cache` first).

## Options

| Option | Description |
|---|---|
| `-b`, `--build` | Rebuild the images (without the layer cache) before starting. Needs `pyproject.toml` and `uv.lock`. |
| `-d`, `--detach` | Run in the background. |

## Requirements

- **Docker** on `PATH`. Without it the command stops with a one-line error
  (`'docker' was not found on PATH; …`) instead of a traceback.
- **`pyproject.toml` and `uv.lock`** for `--build`: the images install your dependencies with
  `uv sync --locked`. If either is missing the command exits: with only `uv.lock` missing,
  `Missing uv.lock. The images install dependencies from uv.lock: run uv lock here.`; without a
  `pyproject.toml`, it says to run `reflowfy init` for one, then `uv lock`.
- **The Reflowfy base image**, loaded with `docker load` (see
  [Installation](../getting-started/installation.md#the-base-image-for-docker-builds)). With
  `--build`, a base image (`REFLOWFY_BASE_IMAGE` from the environment, else `.env`) that is not
  loaded in Docker prints a yellow warning saying to `docker load` it. Only a warning: the image
  may be in a registry the build can pull from.

## Examples

```bash
# First start
reflowfy run --build

# In the background
reflowfy run --build -d

# After editing a pipeline: rebuild and restart
reflowfy run --build -d

# Stop the stack
docker compose down
```

## What starts

| Service | Port | Description |
|---|---|---|
| `postgres` | 5432 | State: executions, jobs, schedules, dedup hashes |
| `pgadmin` | 5050 | PostgreSQL web UI |
| `reflow-manager` | 8001 | Orchestrator, in `EXECUTION_MODE=local`: it runs the jobs itself |
| `api` | 8000 | Typed run routes and Swagger UI (`/docs`) |

There is **no Kafka and no worker** in this stack: jobs run in the manager process. A run route
called without `mode` uses the manager's `EXECUTION_MODE`, `local` here:

```bash
curl -X POST "http://localhost:8000/pipelines/my_pipeline/run"
```

To try the distributed path (Kafka and workers) locally, see
[Docker Compose](../deployment/docker-compose.md).
