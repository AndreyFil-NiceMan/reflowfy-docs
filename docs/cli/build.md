---
sidebar_position: 4
---

# reflowfy build

Build the three service images from your project and push them to a registry
(OpenShift-ready).

| Image | Dockerfile | Role |
|---|---|---|
| `reflowfy-api` | `Dockerfile.api` | Typed run routes, Swagger UI |
| `reflowfy-reflow-manager` | `Dockerfile.reflow-manager` | Orchestrator |
| `reflowfy-worker` | `Dockerfile.worker` | Job consumers (KEDA-autoscaled) |

Each is tagged `<registry>/<project>/<image>:<tag>`. Without `--tag` each image gets two tags,
`:latest` and `:<reflowfy version>`, which is the tag `reflowfy deploy` deploys by default.

## Usage

```bash
reflowfy build [OPTIONS]
```

Run it from the project root. The Dockerfiles in the current directory are used (the ones
`reflowfy init` wrote); a warning is printed if there is no `src/pipelines/` folder.

## Options

| Option | Env var | Default | Description |
|---|---|---|---|
| `--registry` | `REGISTRY` | _(required)_ | Registry host, e.g. `registry.lab.local`. |
| `--project` | `PROJECT` | `reflowfy` | Path segment in the image name. |
| `--push` / `--no-push` | | `--push` | Push the images after building. |
| `--no-cache` | | off | Build without the Docker layer cache. |
| `-t`, `--tag` | `IMAGE_TAG` | `latest` + version | One specific tag instead of the two default ones. `IMAGE_TAG` is the variable `reflowfy deploy` reads, so both use the same tag. |

Values come from flags first, then the environment, then `.env` in the current directory.

## Requirements

- **Docker** with BuildKit (the default in current Docker). A missing `docker` gives a one-line
  error.
- **`pyproject.toml` and `uv.lock`.** The images run `uv sync --locked`, so the build refuses to
  start without them (with only `uv.lock` missing it says to run `uv lock`), and fails if
  `uv.lock` is stale: run `uv lock` (or `uv add <package>`) after changing dependencies.
- **The base image.** The images build `FROM` `REFLOWFY_BASE_IMAGE` (from the environment, else
  the project's `.env`, as Docker Compose reads it; default `reflowfy-base:latest`), which you
  load from the GitHub Release tar. That image decides the Reflowfy version inside the
  containers. If it is not loaded in Docker, the build prints a yellow warning saying to
  `docker load` it (only a warning: it may be in a registry the build pulls from). See
  [Installation](../getting-started/installation.md#the-base-image-for-docker-builds).

With `--no-push` the final banner reads `Build Complete (not pushed)`. When docker fails, the
command names its exit code and points at docker's own output above (with `--push`, it asks
whether the registry is reachable and you are logged in), and exits 1.

## What goes into an image

Each Dockerfile copies `pyproject.toml` and `uv.lock`, installs your locked dependencies into the
base image's virtualenv (a cached layer, rebuilt only when those two files change), copies
`src/`, sets `PYTHONPATH=/app/src:/app` and `PIPELINE_MODULE=pipelines`, and switches to the
non-root user `10001` (group `0`), so the pods run on OpenShift's restricted policy and with
`runAsNonRoot` on Kubernetes. `.dockerignore` keeps `.env` and `.venv/` out of the build context.

## Examples

```bash
# Build and push with the values from .env
reflowfy build

# Explicit registry and project
reflowfy build --registry registry.lab.local --project data-team

# Build only, no push
reflowfy build --no-push

# A release tag
reflowfy build -t 2026-12-14
reflowfy deploy -t 2026-12-14
```

## Next

[`reflowfy deploy`](./deploy.md) installs the images with Helm.
