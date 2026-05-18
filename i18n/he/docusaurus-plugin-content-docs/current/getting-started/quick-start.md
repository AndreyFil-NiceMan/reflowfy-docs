---
sidebar_position: 2
---

# התחלה מהירה

הפעל פייפליין בפחות מ-5 דקות.

## 1. יצירת פרויקט

```bash
reflowfy init my_project
cd my_project
```

פקודה זו מייצרת:

```
my_project/
├── pipelines/
│   └── my_pipeline.py
├── sources/
├── destinations/
├── transformations/
├── .env
└── docker-compose.yml
```

## 2. בחינת הפייפליין לדוגמה

`pipelines/my_pipeline.py` נוצר מראש ומוכן להרצה:

```python
from reflowfy import AbstractPipeline, console_destination, mock_source

class MyPipeline(AbstractPipeline):
    name = "my_pipeline"

    def define_source(self, runtime_params):
        return mock_source(data=[
            {"id": 1, "name": "Alice"},
            {"id": 2, "name": "Bob"},
        ])

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return console_destination()
```

## 3. בדיקה מקומית (ללא Docker)

```bash
reflowfy test my_pipeline
```

פלט:

```
================================================================================
📤 CONSOLE DESTINATION - Sending 2 records
================================================================================

Record 1:
{
  "id": 1,
  "name": "Alice"
}

Record 2:
{
  "id": 2,
  "name": "Bob"
}
```

## 4. הרצת המחסנית המלאה

הפעל את המחסנית המבוזרת המלאה (דורש Docker):

```bash
reflowfy run --build
```

פקודה זו מפעילה: API, ReflowManager, Kafka, PostgreSQL ו-Workers באמצעות Docker Compose.

## 5. הפעלת פייפליין דרך HTTP

```bash
curl -X POST http://localhost:8001/run \
  -H "Content-Type: application/json" \
  -d '{
    "pipeline_name": "my_pipeline",
    "runtime_params": {}
  }'
```

תגובה:

```json
{
  "execution_id": "abc123",
  "status": "dispatched"
}
```

## השלבים הבאים

- [מבנה הפרויקט](/getting-started/project-structure) — הבן מה תפקיד כל תיקייה
- [מושגי ליבה: פייפליינים](/core-concepts/pipelines) — למד את ה-API המלא של הפייפליין
- [עיון במקורות](/sources/elasticsearch) — התחבר לנתונים אמיתיים
