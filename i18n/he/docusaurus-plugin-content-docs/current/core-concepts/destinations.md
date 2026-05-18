---
sidebar_position: 3
---

# יעדים

יעד מגדיר **לאן הולכים הנתונים המעובדים**. יעדים מקבלים את האצווה הסופית של רשומות לאחר שכל הטרנספורמציות הופעלו.

## יעדים מובנים

| יעד | מחלקה | מקרה שימוש |
|---|---|---|
| Kafka | `KafkaDestination` | סטרימינג אירועים בתפוקה גבוהה |
| HTTP API | `ApiDestination` | Webhooks ונקודות קצה REST |
| Console | `ConsoleDestination` | בדיקות מקומיות וניפוי שגיאות |

ראה [עיון ביעדים](/destinations/kafka) לתצורה המלאה של כל אחד.

## יעדים לשימוש חוזר עם `@destination`

הגדר יעד מראש פעם אחת ועשה בו שימוש חוזר בפייפליינים שונים:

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

השתמש בו בתוך `define_destination()`:

```python
def define_destination(self, records, runtime_params):
    return prod_kafka()
```

## תצורת ניסיון חוזר

כל היעדים תומכים בהתנהגות ניסיון חוזר הניתנת להגדרה:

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

## בדיקות תקינות

יעדי API ו-Kafka תומכים בבדיקות תקינות לאימות קישוריות לפני הרצת פייפליין:

```python
from reflowfy import api_destination

api_destination(
    url="https://api.example.com/webhook",
    health_check_enabled=True,  # ברירת מחדל: True
)
```

## יעדים מותאמים אישית

צור תת-מחלקה של `BaseDestination` וממש את `send()`:

```python
from reflowfy.destinations.base import BaseDestination

class MyDestination(BaseDestination):
    async def send(self, records, metadata=None):
        for record in records:
            await my_client.write(record)
```
