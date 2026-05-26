---
sidebar_position: 5
---

# reflowfy deploy

Deploy the Reflowfy stack to OpenShift or Kubernetes.

## Usage

```bash
reflowfy deploy
```

## Prerequisites

1. Configure `.env` with your registry and cluster details:

```bash
REGISTRY=ghcr.io/myname
dataset=my-project
KAFKA_BOOTSTRAP_SERVERS=prod-kafka:9092
POSTGRES_URL=postgresql://user:pass@postgres:5432/reflowfy
```

2. Be authenticated to your container registry:

```bash
docker login 
```

3. Have `kubectl` or `oc` configured with cluster access.
```bash
oc login
```

## What It Does

1. Builds Docker images
2. Pushes images to the configured registry
3. Applies Kubernetes/OpenShift manifests (Deployment, Service, KEDA ScaledObject)
4. Dynamically injects your `pipelines/`, `sources/`, `destinations/`, `transformations/` code into the containers

## Example

```bash
reflowfy build
reflowfy deploy
```

After deploy, trigger pipelines via the ReflowManager URL configured in your cluster.
