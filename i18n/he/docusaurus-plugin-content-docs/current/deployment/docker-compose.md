---
sidebar_position: 1
---

# Docker Compose (מקומי)

קובץ `docker-compose.yml` שנוצר על ידי `reflowfy init` מפעיל את כל מחסנית Reflowfy באופן מקומי לצורכי פיתוח ובדיקות.

## הפעלת המחסנית

```bash
# First time: build images
reflowfy run --build

# Subsequent starts
reflowfy run -d

# Or directly with docker compose
docker compose up --build
```

## שירותים

| שירות | פורט | תיאור |
|---|---|---|
| `api` | 8000 | נקודת כניסה FastAPI (גילוי pipelines) |
| `reflow_manager` | 8001 | מתזמן — הגבלת קצב, שיגור משימות |
| `worker` | — | צרכן משימות (מוגדל על ידי KEDA בסביבת ייצור) |
| `kafka` | 9092 | תור משימות |
| `postgres` | 5432 | אחסון מצב ונקודות ביקורת |

## משתני סביבה

הגדר באמצעות קובץ `.env` בשורש הפרויקט:

```bash
# Kafka
KAFKA_BOOTSTRAP_SERVERS=kafka:9092
KAFKA_TOPIC=reflow.jobs
KAFKA_GROUP_ID=reflowfy-workers

# PostgreSQL
POSTGRES_URL=postgresql://postgres:postgres@postgres:5432/reflowfy

# API
API_HOST=0.0.0.0
API_PORT=8000

# ReflowManager
REFLOW_MANAGER_HOST=0.0.0.0
REFLOW_MANAGER_PORT=8001
```

## עצירת המחסנית

```bash
docker compose down

# Remove volumes (wipe PostgreSQL state)
docker compose down -v
```

## בדיקת תקינות שירותים

```bash
reflowfy check
```

או ישירות:

```bash
curl http://localhost:8001/health
```
