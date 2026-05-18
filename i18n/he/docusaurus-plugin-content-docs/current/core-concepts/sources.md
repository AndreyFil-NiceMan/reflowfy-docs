---
sidebar_position: 2
---

# מקורות

מקור מגדיר **מאיפה מגיעים הנתונים**. הוא אחראי על שליפת רשומות, ובמצב מבוזר — על פיצול העבודה למשימות שעובדי Kafka צורכים במקביל.

## מקורות מובנים

| מקור | מחלקה | מקרה שימוש |
|---|---|---|
| Elasticsearch | `ElasticSource` | עימוד מבוסס Scroll |
| SQL | `SqlSource` | עימוד לפי טווח מזהה או היסט |
| REST API (עם עימוד) | `PaginatedAPISource` | עימוד לפי היסט, עמוד, cursor, או Link |
| S3 | `S3Source` | רישום אובייקטים בדלי וקריאת תוכן |

ראה [עיון במקורות](/sources/elasticsearch) לתצורה המלאה של כל אחד.

## מקורות לשימוש חוזר עם `@source`

הגדר מקור מראש פעם אחת ועשה בו שימוש חוזר בפייפליינים שונים:

```python
# sources/prod_elastic.py
import os
from reflowfy import source, elastic_source

@source("prod_elastic")
def prod_elastic(**overrides):
    return elastic_source(
        url=os.getenv("ELASTIC_URL"),
        index="production-logs",
        **overrides
    )
```

השתמש בו בתוך `define_source()`:

```python
def define_source(self, runtime_params):
    return prod_elastic(base_query={"query": {"match_all": {}}})
```

## הזרקת פרמטרי זמן ריצה

תצורות מקור תומכות בתבניות Jinja2. הערכים נפתרים מ-`runtime_params` בזמן הרצה:

```python
elastic_source(
    url="http://es:9200",
    index="users",
    base_query={
        "query": {
            "term": {"env": "{{ env }}"}  # נפתר מ-runtime_params["env"]
        }
    }
)
```

## בדיקות תקינות

רוב המקורות תומכים בבדיקת תקינות אופציונלית שמוודאת קישוריות לפני הרצת פייפליין:

```python
elastic_source(
    url=os.getenv("ELASTIC_URL"),
    index="users",
    health_check_enabled=True,  # ברירת מחדל: True
)
```

## מקורות מותאמים אישית

צור תת-מחלקה של `BaseSource` וממש שלוש מתודות:

```python
from reflowfy.sources.base import BaseSource, SourceJob

class MySource(BaseSource):
    def fetch(self, runtime_params, limit=None):
        # מצב מקומי: החזר רשימת רשומות
        return [{"id": 1}, {"id": 2}]

    def split_jobs(self, runtime_params, batch_size=1000):
        # מצב מבוזר: yield של מופעי SourceJob
        for chunk in self._get_chunks():
            yield SourceJob(data=chunk, metadata={})

    def fetch_jobs(self, runtime_params):
        return self.fetch(runtime_params)
```
