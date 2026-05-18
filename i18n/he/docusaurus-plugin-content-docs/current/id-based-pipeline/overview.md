---
sidebar_position: 1
---

# IdBasedPipeline

`IdBasedPipeline` הוא pipeline מתמחה לתבניות **fan-out לפי מזהה** — כאשר יש צורך לאחזר ולעבד נתונים עבור רשימת מזהים בודדים.

## מתי להשתמש

השתמש ב-`IdBasedPipeline` כאשר:
- יש לך רשימת מזהים (מזהי משתמש, מזהי הזמנה, מפתחות ישויות)
- כל מזהה דורש שאילתת source נפרדת (למשל, `/users/{id}/records`)
- ברצונך ש-Kafka יבצע עיבוד מקביל עבור אלפי מזהים

השתמש ב-`AbstractPipeline` כאשר אתה מבצע עימוד (pagination) על מערך נתונים גדול אחד ללא לוגיקה לפי מזהה.

## איך זה עובד

1. אתה מספק `ids` ב-`runtime_params`
2. Reflowfy יוצר עבודה אחת לכל מזהה (או לכל אצווה של מזהים אם `ids_batch_size > 1`)
3. כל עבודה קוראת ל-`define_source()` עם `current_ids` שמוזרק ל-`runtime_params`
4. Workers מעבדים כל עבודה באופן עצמאי ומקבילי

## הגדרת IdBasedPipeline

```python
from reflowfy.core.id_based_pipeline import IdBasedPipeline
from reflowfy import paginated_api_source, kafka_destination

class UserRecordsPipeline(IdBasedPipeline):
    name = "user_records"
    rate_limit = 20

    def define_source(self, runtime_params):
        # current_ids is always a list — even in single-ID mode it's [id]
        user_id = runtime_params["current_ids"][0]
        return paginated_api_source(
            base_url="https://api.example.com",
            endpoint=f"/users/{user_id}/records",
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return kafka_destination(
            bootstrap_servers="kafka:9092",
            topic="user-records",
        )
```

## הפעלה

ספק `ids` ב-`runtime_params`:

```bash
curl -X POST http://localhost:8001/run \
  -H "Content-Type: application/json" \
  -d '{
    "pipeline_name": "user_records",
    "runtime_params": {
      "ids": [1001, 1002, 1003, 1004, 1005]
    }
  }'
```

Reflowfy יוצר 5 עבודות — אחת לכל מזהה — המשוגרות ל-Kafka במקביל.

## מצב אצווה (`ids_batch_size`)

עיבוד מספר מזהים לכל קריאת source (שימושי כאשר ה-API שלך מקבל שאילתות מזהה בכמות גדולה):

```python
class BulkSyncPipeline(IdBasedPipeline):
    name = "bulk_sync"
    ids_batch_size = 10  # 10 IDs per source call

    def define_source(self, runtime_params):
        ids = runtime_params["current_ids"]  # list of up to 10
        ids_param = ",".join(str(i) for i in ids)
        return paginated_api_source(
            base_url="https://api.example.com",
            endpoint=f"/items?ids={ids_param}",
            data_key="items",
        )
```

עם 100 מזהים ו-`ids_batch_size=10`, Reflowfy יוצר 10 עבודות (10 מזהים כל אחת).

## פרמטר `ids` מובנה

`IdBasedPipeline` כולל באופן אוטומטי פרמטר `ids` חובה. אין צורך להצהיר עליו ב-`define_parameters()`. הוא מוזרק כ-`current_ids` לכל קריאת source.

## ראה גם

- [דוגמאות](/id-based-pipeline/examples) — דוגמאות עבודה מלאות
- [AbstractPipeline](/core-concepts/pipelines) — pipeline סטנדרטי למערכי נתונים גדולים
