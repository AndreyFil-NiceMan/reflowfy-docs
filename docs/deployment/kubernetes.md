---
sidebar_position: 2
---

# Kubernetes / KEDA

Reflowfy deploys to Kubernetes (or OpenShift) via Helm, with optional KEDA
autoscaling for workers.

## Prerequisites

- Kubernetes cluster (or OpenShift)
- `helm` installed, and `kubectl` / `oc` authenticated
- Container registry access
- KEDA installed if you want autoscaling (`helm install keda kedacore/keda`)

## Configure `.env`

```bash
REGISTRY=registry.lab.local
PROJECT=my-reflowfy-project
KAFKA_BOOTSTRAP_SERVERS=kafka.prod.example.com:9092
KAFKA_SASL_PASSWORD=...
```

## Deploy

```bash
reflowfy build    # build + push images to $REGISTRY/$PROJECT
reflowfy deploy   # helm upgrade --install using those images
```

`build` pushes the images; `deploy` runs `helm upgrade --install` and points the API,
ReflowManager, and Worker deployments at them. See the [build](../cli/build) and
[deploy](../cli/deploy) commands for all options.

## KEDA Autoscaling

Enable with `reflowfy deploy --keda`. Workers then scale on Kafka consumer-group lag:

- **0 workers** when the queue is empty
- up to **`--keda-max`** workers as lag grows

```bash
reflowfy deploy --keda --keda-min 0 --keda-max 20 --keda-lag-threshold 10
```

## Monitor Pipelines

```bash
# Execution status
curl http://your-reflow-manager-url/executions

# Dead-letter queue
curl http://your-reflow-manager-url/dlq
```
