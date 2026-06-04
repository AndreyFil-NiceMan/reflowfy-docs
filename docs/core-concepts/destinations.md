---
sidebar_position: 3
---

# Destinations

A destination defines **where processed data goes**. Destinations receive the final batch of records after all transformations have been applied.

## Built-in Destinations

| Destination | Class | Use Case |
|---|---|---|
| Kafka | `KafkaDestination` | High-throughput event streaming |
| HTTP API | `ApiDestination` | Webhooks and REST endpoints |
| Console | `ConsoleDestination` | Local testing and debugging |

See [Destinations Reference](/destinations/kafka) for full configuration of each.

## Reusable Destinations with `@destination`

Pre-configure a destination once and reuse it across pipelines:

```python
# destinations/prod_kafka.py
from reflowfy import destination, kafka_destination

@destination("prod_kafka")
def prod_kafka(**overrides):
    return kafka_destination(
        bootstrap_servers="kafka:9092",
        topic="processed-events",
        **overrides
    )
```

Use it inside `define_destination()`:

```python
def define_destination(self, records, runtime_params):
    return prod_kafka()
```

## Retry Configuration

All destinations support configurable retry behavior:

```python
from reflowfy.destinations.base import RetryConfig
from reflowfy import kafka_destination

kafka_destination(
    bootstrap_servers="kafka:9092",
    topic="output",
    retry_config=RetryConfig(
        max_attempts=3,
        wait_seconds=2.0,
    )
)
```

## Health Checks

API and Kafka destinations support health checks to verify connectivity before a pipeline runs:

```python
from reflowfy import api_destination

api_destination(
    url="https://api.example.com/webhook",
    health_check_enabled=True,  # default: True
)
```

The Kafka destination additionally supports an opt-in **consumer-lag guard**: before
dispatch, it measures how far behind a downstream consumer group is and blocks the run
(rescheduling it via the DLQ) when the lag exceeds a threshold.

```python
from reflowfy import kafka_destination

kafka_destination(
    bootstrap_servers="kafka:9092",
    topic="processed-logs",
    lag_health_check_enabled=True,        # default: False
    consumer_group_id="downstream-consumers",
    lag_threshold=5000,
)
```

See the [Kafka destination reference](../destinations/kafka.md#consumer-lag-health-check) for details.
