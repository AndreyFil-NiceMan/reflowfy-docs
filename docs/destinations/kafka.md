---
sidebar_position: 1
---

# Kafka Destination

The `KafkaDestination` sends records to Apache Kafka using an async `aiokafka` producer. Supports SASL authentication, compression, configurable retry, and an opt-in consumer-lag health check that guards the destination topic.

## Import

```python
from reflowfy import kafka_destination
```

## Configuration

| Parameter | Type | Default | Description |
|---|---|---|---|
| `bootstrap_servers` | `str \| list` | required | Kafka broker addresses |
| `topic` | `str` | required | Target topic name |
| `compression_type` | `str` | `"gzip"` | `gzip`, `snappy`, or `lz4` |
| `security_protocol` | `str` | `None` | e.g. `"SASL_PLAINTEXT"` |
| `sasl_mechanism` | `str` | `None` | e.g. `"SCRAM-SHA-256"` |
| `sasl_username` | `str` | `None` | SASL username |
| `sasl_password` | `str` | `None` | SASL password |
| `retry_config` | `RetryConfig` | `None` | Retry policy |
| `lag_health_check_enabled` | `bool` | `False` | Enable the consumer-lag health check before dispatch |
| `consumer_group_id` | `str` | `None` | Consumer group to monitor for lag (**required** when the check is enabled) |
| `lag_threshold` | `int` | `10000` | Max consumer lag (records) allowed before dispatch is blocked |
| `lag_check_timeout` | `float` | `10.0` | Timeout in seconds for the lag measurement |

## Example

```python
from reflowfy import AbstractPipeline, elastic_source, kafka_destination

class SyncPipeline(AbstractPipeline):
    name = "sync_to_kafka"

    def define_source(self, runtime_params):
        return elastic_source(
            url="http://elasticsearch:9200",
            index="users",
            base_query={"query": {"match_all": {}}},
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return kafka_destination(
            bootstrap_servers="kafka:9092",
            topic="processed-users",
            compression_type="gzip",
        )
```

## With SASL Authentication

```python
kafka_destination(
    bootstrap_servers="kafka.prod.example.com:9093",
    topic="output-events",
    security_protocol="SASL_PLAINTEXT",
    sasl_mechanism="SCRAM-SHA-256",
    sasl_username="kafka-user",
    sasl_password="kafka-password",
)
```

## With Retry Policy

```python
from reflowfy.destinations.base import RetryConfig

kafka_destination(
    bootstrap_servers="kafka:9092",
    topic="output",
    retry_config=RetryConfig(max_attempts=5, wait_seconds=3.0),
)
```

## Consumer Lag Health Check

When `lag_health_check_enabled=True`, Reflowfy measures the **consumer lag** on the
destination topic before dispatching a pipeline's jobs. Lag is the number of records
that have been written to the topic but not yet consumed by `consumer_group_id` (summed
across all partitions). If the lag exceeds `lag_threshold`, dispatch is blocked — this
guards the destination by preventing Reflowfy from piling more records onto a topic whose
downstream consumers are already falling behind.

```python
kafka_destination(
    bootstrap_servers="kafka:9092",
    topic="processed-logs",
    lag_health_check_enabled=True,
    consumer_group_id="downstream-consumers",
    lag_threshold=5000,
    lag_check_timeout=10.0,
)
```

**Behavior:**

- **Off by default.** Set `lag_health_check_enabled=True` to opt in.
- `consumer_group_id` is **required** when the check is enabled — configuration validation fails otherwise.
- The check runs **before dispatch** in both local and distributed execution modes.
- **Fails open.** Any error while measuring lag (broker unreachable for the check, the group has no committed offsets yet, timeout) is treated as healthy, so a broken check never blocks the pipeline. Only a lag value strictly above `lag_threshold` blocks dispatch.
- When lag exceeds the threshold, the execution is marked **failed** and the run is automatically rescheduled through the Dead Letter Queue (DLQ) — retried after ~5 minutes, up to 5 times.

## Reusable Destination

```python
# destinations/prod_kafka.py
import os
from reflowfy import destination, kafka_destination

@destination("prod_kafka")
def prod_kafka(**overrides):
    return kafka_destination(
        bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092"),
        topic=os.getenv("KAFKA_OUTPUT_TOPIC", "output"),
        **overrides,
    )
```
