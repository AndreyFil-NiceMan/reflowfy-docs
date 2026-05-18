---
sidebar_position: 3
---

# reflowfy run

הפעלת ה-stack המלא של Reflowfy (API, ReflowManager, Workers, Kafka, PostgreSQL) באמצעות Docker Compose.

## שימוש

```bash
reflowfy run [OPTIONS]
```

## אפשרויות

| אפשרות | תיאור |
|---|---|
| `--build` | בנייה מחדש של תמונות Docker לפני ההפעלה |
| `-d`, `--detach` | הרצה ברקע (מצב מנותק) |

## דוגמאות

```bash
# First-time start (build images)
reflowfy run --build

# Start in background
reflowfy run -d

# Start with rebuild in background
reflowfy run --build -d

# Stop the stack
docker compose down
```

## מה מופעל

| שירות | פורט | תיאור |
|---|---|---|
| API | 8000 | נקודת כניסה של FastAPI |
| ReflowManager | 8001 | מתזמן ה-pipelines |
| Kafka | 9092 | תור עבודות |
| PostgreSQL | 5432 | אחסון מצב |
| Workers | — | צרכנים בקנה מידה אוטומטי של KEDA |

## הפעלת Pipeline לאחר ההתחלה

```bash
curl -X POST http://localhost:8001/run \
  -H "Content-Type: application/json" \
  -d '{"pipeline_name": "my_pipeline", "runtime_params": {}}'
```
