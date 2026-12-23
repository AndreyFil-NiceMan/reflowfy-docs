---
sidebar_position: 6
---

# reflowfy check

Show the health of a **deployed** stack: the pods of the `reflowfy` Helm release.

:::note Not a pipeline check
`reflowfy check` does not validate your pipelines or your local stack. To check that the project
loads, run [`reflowfy validate`](./validate.md); to run a pipeline, [`reflowfy test`](./test.md); for the local Compose stack, use `docker compose ps` or the
`/health` routes.
:::

## Usage

```bash
reflowfy check [--namespace <ns>]
```

It runs:

```bash
kubectl get pods -l app.kubernetes.io/instance=reflowfy
```

in the namespace given with `--namespace` or `NAMESPACE` (in `.env`, the one `reflowfy deploy`
uses), else the namespace of your current `kubectl` context. It needs
`kubectl` on `PATH`; without it the command stops with a one-line error, and a failing
`kubectl` exits with its exit code.

## Example

```
🔍 Checking Pod Status...
NAME                                       READY   STATUS    RESTARTS   AGE
reflowfy-api-6c9d8f7b5-2xk4q               1/1     Running   0          3m
reflowfy-reflow-manager-7f4b9c6d8-p9wzl    1/1     Running   0          3m
reflowfy-worker-5d7c8b9f6-hk2mn            1/1     Running   0          3m
```

## Going further

```bash
# Service health (no token needed even with REFLOWFY_API_TOKEN set)
curl http://<manager-route>/health
curl http://<api-route>/health

# Worker autoscaling
kubectl get scaledobject

# Logs of the manager
kubectl logs deploy/reflowfy-reflow-manager
```

See [Kubernetes](../deployment/kubernetes.md) and [Observability](../operations/observability.md).
