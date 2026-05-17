---
sidebar_position: 1
---

# Kafka Destination

The `KafkaDestination` sends records to Apache Kafka using an async `aiokafka` producer. Supports SASL authentication, compression, and configurable retry.

## Import

```python
from reflowfy import kafka_destination
# or
from reflowfy.destinations.kafka import KafkaDestination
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
