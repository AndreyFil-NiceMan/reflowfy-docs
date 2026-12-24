---
description: "Install the reflowfy package and CLI with pip or uv, and what a project made by reflowfy init already has."
sidebar_position: 1
---

# Installation

## Requirements

- Python 3.10 or newer
- [uv](https://docs.astral.sh/uv/) (recommended, and required by the scaffolded project's
  Docker builds) or pip
- Docker, only to run the full stack locally (`reflowfy run`) or build images (`reflowfy build`)
- `kubectl` and Helm 3, only to deploy (`reflowfy deploy`, `reflowfy check`)

## Install the CLI and framework

```bash
pip install reflowfy
```

Or with uv, as a global tool:

```bash
uv tool install reflowfy
```

Inside a project made by `reflowfy init`, `reflowfy` is already a dependency in
`pyproject.toml`, so `uv run reflowfy ...` uses the project's own version.

### Optional extras

| Need | Install |
|---|---|
| Test your pipelines with pytest (`reflowfy.testing`, the `mock_http` fixture) | `uv add --dev "reflowfy[test]"` (already there in a project made by `reflowfy init`) |
| The S3 source and destination (`s3_source`, `s3_destination`) | `uv add boto3` |
| The RabbitMQ destination (`rabbitmq_destination`) | `uv add "reflowfy[rabbitmq]"` (already in the base image) |
| The IBM MQ destination (`ibm_mq_destination`) | `uv add "reflowfy[ibmmq]"`, and [IBM's client library](../destinations/ibm-mq.md#install-the-client) |

## Verify

```bash
reflowfy --version
# or
reflowfy version
```

```
reflowfy 1.2.0
```

## The base image (for Docker builds)

The service images your project builds (`api`, `reflow-manager`, `worker`) start `FROM` a
**base image** that already holds Reflowfy and its dependencies. It is published as a
`reflowfy-base-<version>.tar.gz` file attached to each GitHub Release (a release is not a
container registry, so it cannot be pulled). Load it once per version:

```bash
docker load < reflowfy-base-1.2.0.tar.gz
# loads reflowfy-base:1.2.0 and reflowfy-base:latest
```

`REFLOWFY_BASE_IMAGE` in your project's `.env` (default `reflowfy-base:latest`) chooses which
base image `reflowfy run --build` and `reflowfy build` use. The base image, not your lock file,
decides which Reflowfy version runs in the containers.

You do not need the base image for `reflowfy test` or for pytest: those run in your own Python
environment.

Moving a project to a newer release: [Upgrading](../deployment/upgrading.md).

## Next

- [Quick Start](quick-start.md): scaffold a project and run your first pipeline.
- [`reflowfy skill install`](../cli/skill.md): point your coding agents at this documentation over MCP.
