---
sidebar_position: 5
---

# reflowfy deploy

Deploy the Reflowfy stack to OpenShift or Kubernetes using Helm.

:::warning
`reflowfy deploy` does **not** build images. Run [`reflowfy build --push`](./build) first to
build and push the images to your registry — deploy just pulls and deploys them.
:::

## Usage

```bash
reflowfy deploy
```

## Prerequisites

1. Configure `.env` with your registry and cluster details:

```bash
REGISTRY=registry.lab.local
PROJECT=my-project
KAFKA_BOOTSTRAP_SERVERS=prod-kafka:9092
KAFKA_SASL_PASSWORD=...
```

2. Be authenticated to your container registry:

```bash
docker login registry.lab.local
```

3. Have `kubectl` or `oc` configured with cluster access:

```bash
oc login
```

## Example

```bash
reflowfy build
reflowfy deploy
```

After deploy, trigger pipelines via the ReflowManager URL configured in your cluster.
