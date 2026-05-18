---
sidebar_position: 1
---

# יעד Kafka

`KafkaDestination` שולח רשומות ל-Apache Kafka באמצעות מפיק `aiokafka` אסינכרוני. תומך באימות SASL, דחיסה, וניסיון חוזר הניתן להגדרה.

## ייבוא

```python
from reflowfy import kafka_destination
# or
from reflowfy.destinations.kafka import KafkaDestination
```

## תצורה

| פרמטר | סוג | ברירת מחדל | תיאור |
|---|---|---|---|
| `bootstrap_servers` | `str \| list` | required | כתובות ה-Kafka broker |
| `topic` | `str` | required | שם הנושא (topic) היעד |
| `compression_type` | `str` | `"gzip"` | `gzip`, `snappy`, או `lz4` |
| `security_protocol` | `str` | `None` | לדוגמה `"SASL_PLAINTEXT"` |
| `sasl_mechanism` | `str` | `None` | לדוגמה `"SCRAM-SHA-256"` |
| `sasl_username` | `str` | `None` | שם משתמש SASL |
| `sasl_password` | `str` | `None` | סיסמת SASL |
| `retry_config` | `RetryConfig` | `None` | מדיניות ניסיון חוזר |

## דוגמה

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

## עם אימות SASL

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

## עם מדיניות ניסיון חוזר

```python
from reflowfy.destinations.base import RetryConfig

kafka_destination(
    bootstrap_servers="kafka:9092",
    topic="output",
    retry_config=RetryConfig(max_attempts=5, wait_seconds=3.0),
)
```

## יעד לשימוש חוזר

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
