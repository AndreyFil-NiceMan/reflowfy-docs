---
sidebar_position: 7
---

# reflowfy test

הרצת pipeline מקומית במצב תהליך בודד ללא Kafka, Docker או שירותים חיצוניים כלשהם (מלבד ה-source/destination של ה-pipeline עצמו).

## שימוש

```bash
reflowfy test PIPELINE_NAME [--params JSON] [--dry-run] [--limit N]
```

## ארגומנטים ואפשרויות

| ארגומנט/אפשרות | תיאור |
|---|---|
| `PIPELINE_NAME` | שם ה-pipeline להרצה (חייב להתאים לתכונה `name`) |
| `--params JSON` | מחרוזת JSON של פרמטרי זמן ריצה |
| `--dry-run` | הרצת transformations ללא שליחה ל-destination |
| `--limit N` | הגבלת ה-source ל-N רשומות (לבדיקה מהירה) |

## דוגמאות

```bash
# Run with no parameters
reflowfy test my_pipeline

# Run with parameters
reflowfy test user_sync --params '{"env": "dev", "uppercase": true}'

# Dry run (no destination output)
reflowfy test my_pipeline --dry-run

# Limit to first 100 records
reflowfy test my_pipeline --limit 100

# Combine options
reflowfy test filtered_logs --params '{"level": "ERROR"}' --limit 50
```

## איך זה עובד

`reflowfy test` מריץ את ה-pipeline במצב **מקומי**:

1. מגלה ורושם את כל ה-pipelines בספריית `pipelines/` שלך
2. קורא ל-`define_source().fetch(runtime_params, limit=N)` — מחזיר רשומות ישירות
3. מחיל transformations לפי הסדר
4. קורא ל-`define_destination().send(records)` (אלא אם `--dry-run`)
5. מדפיס תוצאות לטרמינל

אין צורך ב-Kafka, Docker, או PostgreSQL.

## בדיקת IdBasedPipeline

העבר `ids` ב-`--params`:

```bash
reflowfy test user_records --params '{"ids": [1, 2, 3]}'
```
