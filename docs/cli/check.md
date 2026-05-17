---
sidebar_position: 6
---

# reflowfy check

Check whether required services (Kafka, PostgreSQL, API) are running and reachable.

## Usage

```bash
reflowfy check
```

## Example

```bash
reflowfy check
```

Output when all services are up:

```
✅ Kafka is reachable at kafka:9092
✅ PostgreSQL is reachable at localhost:5432
✅ ReflowManager API is up at http://localhost:8001
```

Output when a service is down:

```
❌ Kafka is not reachable at kafka:9092
   → Is the stack running? Try: reflowfy run -d
```

## When to Use

Run `reflowfy check` before triggering pipelines to diagnose connection issues without reading logs.
