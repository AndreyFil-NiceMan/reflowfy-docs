---
sidebar_position: 4
---

# reflowfy build

Build and push the Reflowfy Docker images to a private registry (OpenShift-ready).

The command builds three images from the bundled Dockerfiles and tags them as
`<registry>/<project>/<image>:<tag>`:

| Image | Dockerfile | Role |
|---|---|---|
| `reflowfy-api` | `Dockerfile.api` | FastAPI entry point |
| `reflowfy-reflow-manager` | `Dockerfile.reflow-manager` | Pipeline orchestrator |
| `reflowfy-worker` | `Dockerfile.worker` | KEDA-autoscaled consumers |

By default each image is tagged twice — `:latest` and `:<reflowfy version>` — and
pushed to the registry after building.

## Usage

```bash
reflowfy build [OPTIONS]
```

Run it from your project root (the directory containing the `pipelines/` folder).
A warning is printed if no `pipelines/` folder is found.

## Options

| Option | Env var | Default | Description |
|---|---|---|---|
| `--registry` | `REGISTRY` | — (required) | Private registry URL, e.g. `registry.lab.local` |
| `--project` | `PROJECT` | `reflowfy` | Project / namespace name used in the image path |
| `--push` / `--no-push` | — | `--push` | Push images to the registry after building |
| `--no-cache` | — | off | Build images without using the Docker layer cache |
| `--tag`, `-t` | — | `latest` + version | Specific tag for the images (overrides default version tagging) |

`--registry` is required: pass it explicitly or set `REGISTRY` in a `.env` file in the
current directory. If it is missing the command exits with an error.

## Environment variables

| Variable | Default | Description |
|---|---|---|
| `REGISTRY` | — | Default value for `--registry` |
| `PROJECT` | `reflowfy` | Default value for `--project` |
| `IMAGE_TAG` | — | Custom tag for the Reflowfy components (api, worker, manager); blank uses the current package version |
| `PYTHON_IMAGE` | `python:3.11-slim` | Base image passed as the `PYTHON_IMAGE` build arg |
