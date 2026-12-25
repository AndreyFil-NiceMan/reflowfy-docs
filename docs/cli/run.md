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
`docker compose build` first).

## Options

| Option | Description |
|---|---|
| `-b`, `--build` | Rebuild the images before starting. Docker's cache is used, so after a pipeline edit only your code is copied again. Needs `pyproject.toml` and `uv.lock`. |
| `-d`, `--detach` | Run in the background, and print where the API, its Swagger page and the manager are. |

## Requirements

- **Docker** on `PATH`. Without it the command stops with a one-line error
  (`'docker' was not found on PATH; …`) instead of a traceback. With
  `--build`, a Docker that does not answer within 20 seconds stops it with
  `Docker is not responding`: restart Docker and run it again.
- **`pyproject.toml` and `uv.lock`** for `--build`: the images install your dependencies with
  `uv sync --locked`. If either is missing the command exits with
  `Missing uv.lock. The images install dependencies from uv.lock: run reflowfy init for a pyproject.toml, then uv lock.`
- **The Reflowfy base image**, loaded with `docker load` (see
  [Installation](../getting-started/installation.md#the-base-image-for-docker-builds)).

- **Docker Compose 2.30 or later**, for `.env.pipelines`.

It warns, by name, about variables in `.env` or `.env.pipelines` that the containers would not get.

## Examples

```bash
# First start
reflowfy run --build

# In the background
reflowfy run --build -d

# After editing a pipeline: rebuild and restart
reflowfy run --build -d

# Rebuild everything from scratch
docker compose build --no-cache

# Stop the stack
docker compose down
```

In the background, the command ends with the addresses, as published in your
`docker-compose.yml`:

```
  API:      http://localhost:8000
  Swagger:  http://localhost:8000/docs
  Manager:  http://localhost:8001
```

The services may need a few seconds before they answer.

## What starts

| Service | Port | Description |
|---|---|---|
| `postgres` | 5432 | State: executions, jobs, schedules, dedup hashes |
| `pgadmin` | 5050 | PostgreSQL web UI |
| `reflow-manager` | 8001 | Orchestrator, in `EXECUTION_MODE=local`: it runs the jobs itself |
| `api` | 8000 | Typed run routes and Swagger UI (`/docs`) |

There is **no Kafka and no worker** in this stack: jobs run in the manager process.

```bash
curl -X POST "http://localhost:8000/pipelines/my_pipeline/run"
```

To try the distributed path (Kafka and workers) locally, see
[Docker Compose](../deployment/docker-compose.md).
