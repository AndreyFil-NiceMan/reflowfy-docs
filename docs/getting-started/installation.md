---
sidebar_position: 1
---

# Installation

## Requirements

- Python 3.10+
- pip or uv

## Install

```bash
pip install reflowfy
```

Or with uv:

```bash
uv add reflowfy
```

## Verify

```bash
reflowfy --help
```

Expected output:

```
Usage: reflowfy [OPTIONS] COMMAND [ARGS]...

  Reflowfy CLI Tool for easy deployment and management.

Options:
  --help  Show this message and exit.

Commands:
  build   Build Docker images for the project.
  check   Check if required services are running.
  deploy  Deploy the project to OpenShift/Kubernetes.
  init    Initialize a new Reflowfy project.
  new     Scaffold new Reflowfy components.
  run     Start the Reflowfy stack using Docker Compose.
  test    Run a pipeline locally for testing.
```

## Optional Dependencies

Install extras depending on your sources and destinations:

| Extra | When to use |
|---|---|
| `reflowfy[elasticsearch]` | Using `ElasticSource` |
| `reflowfy[sql]` | Using `SqlSource` |
| `reflowfy[s3]` | Using `S3Source` |
| `reflowfy[kafka]` | Using `KafkaDestination` |

```bash
pip install "reflowfy[elasticsearch,kafka]"
```
