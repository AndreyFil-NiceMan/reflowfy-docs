---
sidebar_position: 1
---

# פייפליינים

פייפליין מחבר **מקור** ל**טרנספורמציות** ל**יעד**. הוא יחידת העבודה הבסיסית ב-Reflowfy.

## הגדרת פייפליין

צור תת-מחלקה של `AbstractPipeline` וממש את ארבע המתודות הנדרשות:

```python
from reflowfy import AbstractPipeline, PipelineParameter

class UserSyncPipeline(AbstractPipeline):
    name = "user_sync"           # מזהה ייחודי — מפעיל רישום אוטומטי
    rate_limit = 50              # מקסימום משימות לשנייה (אופציונלי)

    def define_parameters(self):
        return [
            PipelineParameter(name="env", required=True, choices=["dev", "prod"]),
            PipelineParameter(name="uppercase", param_type=bool, default=False),
        ]

    def define_source(self, runtime_params):
        from sources.prod_elastic import prod_elastic
        return prod_elastic(base_query={"query": {"match": {"type": "user"}}})

    def define_transformations(self, records, runtime_params):
        from transformations.clean_names import clean_names
        transforms = [clean_names()]
        if runtime_params.get("uppercase"):
            from transformations.uppercase import uppercase
            transforms.append(uppercase())
        return transforms

    def define_destination(self, records, runtime_params):
        from destinations.prod_kafka import prod_kafka
        return prod_kafka()
```

## רישום אוטומטי

ברגע ש-Python מייבא קובץ המכיל מחלקה עם `name = "..."`, הפייפליין נרשם. אין צורך בקריאות רישום ידניות.

הפקודות `reflowfy test` ו-`reflowfy run` מגלות אוטומטית את כל הקבצים בתיקיית `pipelines/` שלך.

## PipelineParameter

`PipelineParameter` מתאר אילו ערכי זמן ריצה הפייפליין מקבל.

| שדה | סוג | תיאור |
|---|---|---|
| `name` | `str` | מפתח פרמטר המשמש בבקשות API |
| `description` | `str` | תיאור קריא לאדם |
| `required` | `bool` | האם חייב להיות מסופק (ברירת מחדל: `False`) |
| `param_type` | `type` | סוג Python: `str`, `int`, `float`, `bool`, `list`, `dict` |
| `default` | `Any` | ערך ברירת מחדל אם לא סופק |
| `choices` | `list` | ערכים תקפים (אופציונלי) |

## הגבלת קצב

`rate_limit` שולט בכמה משימות נשלחות לשנייה ל-Kafka. השתמש בו כדי להגן על מערכות downstream.

```python
class SlowPipeline(AbstractPipeline):
    name = "slow_pipeline"
    rate_limit = 5  # מקסימום 5 משימות/שנייה
```

ניתן גם להפוך אותו לדינמי:

```python
def define_rate_limit(self, runtime_params):
    return 5 if runtime_params.get("env") == "prod" else 100
```

## תזמון Cron

ניתן לתזמן פייפליינים עם ביטוי cron:

```python
class DailyReportPipeline(AbstractPipeline):
    name = "daily_report"
    schedule = "0 6 * * *"  # כל יום ב-6:00 UTC (cron בן 5 שדות)
```

## הפעלה דרך HTTP

```bash
curl -X POST http://localhost:8001/run \
  -H "Content-Type: application/json" \
  -d '{
    "pipeline_name": "user_sync",
    "runtime_params": {"env": "prod", "uppercase": true}
  }'
```

## הרצת בדיקה (Dry Run)

בדיקה ללא תופעות לוואי — הטרנספורמציות רצות אך היעד אינו מקבל נתונים:

```bash
curl -X POST http://localhost:8001/run \
  -d '{"pipeline_name": "user_sync", "runtime_params": {}, "dry_run": true}'
```

## ראה גם

- [IdBasedPipeline](/id-based-pipeline/overview) — לתבניות fan-out לפי מזהה
- [מצבי הרצה](/core-concepts/execution-modes) — מקומי לעומת מבוזר
