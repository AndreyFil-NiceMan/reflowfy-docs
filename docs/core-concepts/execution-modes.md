---
sidebar_position: 5
---

# Execution Modes

Reflowfy has two execution modes: **local** for development and **distributed** for production.

## Local Mode

In local mode, the pipeline runs in a single Python process with no Kafka or Kubernetes.

Use `reflowfy test` to run locally:

```bash
reflowfy test my_pipeline --params '{"env": "dev"}'
```

**What happens:**
1. Source `fetch()` is called directly — returns records as a list
2. Transformations apply in order
3. Destination `send()` is called with the final records
4. Results print to console (if using `ConsoleDestination`)

Best for: development, CI, unit testing, dry runs.

## Distributed Mode

In distributed mode, the full Kafka-backed stack processes millions of records in parallel.

```
POST /run
  ↓
ReflowManager (port 8001)
  ↓ rate-limited dispatch
Kafka Topic (reflow.jobs)
  ↓
Worker Pool (KEDA-autoscaled)
  ↓ results written to PostgreSQL
```

**What happens:**
1. Source `split_jobs()` is called — yields `SourceJob` objects
2. Each job is rate-limited and dispatched to the `reflow.jobs` Kafka topic
3. Workers consume jobs, apply transformations, send to destination
4. Execution state is tracked in PostgreSQL
5. KEDA scales workers from 0 to N based on Kafka lag

Start the full stack:

```bash
reflowfy run --build   # first time (builds images)
reflowfy run -d        # subsequent starts (background)
```

Trigger a pipeline:

```bash
curl -X POST http://localhost:8001/run \
  -H "Content-Type: application/json" \
  -d '{"pipeline_name": "my_pipeline", "runtime_params": {}}'
```

## Choosing a Mode

| | Local | Distributed |
|---|---|---|
| Kafka required | No | Yes |
| Docker required | No | Yes |
| Scale | Single process | Unlimited workers |
| Use for | Dev, testing, CI | Production, large datasets |
| Command | `reflowfy test` | `reflowfy run` + HTTP |
