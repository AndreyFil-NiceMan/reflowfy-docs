---
sidebar_position: 3
---

# מבנה הפרויקט

לאחר הרצת `reflowfy init my_project`, מתקבלת המבנה הבא:

```
my_project/
├── pipelines/          # הגדרות פייפליין (נרשמות אוטומטית)
├── sources/            # פונקציות factory של @source לשימוש חוזר
├── destinations/       # פונקציות factory של @destination לשימוש חוזר
├── transformations/    # פונקציות factory של @transformation לשימוש חוזר
├── queries/            # תבניות שאילתות Jinja2 (למשל, Elasticsearch DSL)
├── .env                # משתני סביבה
└── docker-compose.yml  # מחסנית פיתוח מקומית
```

## pipelines/

כל קובץ Python בתיקייה זו המגדיר מחלקה עם `name = "..."` מתגלה ונרשם אוטומטית. אין צורך בייבואים ב-`__init__.py`.

```python
# pipelines/user_sync.py
class UserSyncPipeline(AbstractPipeline):
    name = "user_sync"  # ← זה מפעיל את הרישום האוטומטי
    ...
```

## sources/

factory מקורות מוגדרים מראש לשימוש חוזר, מעוטרים עם `@source`. יש לייבא ולקרוא להם בתוך `define_source()`.

```python
# sources/prod_elastic.py
from reflowfy import source, elastic_source

@source("prod_elastic")
def prod_elastic(**overrides):
    return elastic_source(url="http://es:9200", index="users", **overrides)
```

## destinations/

אותו תבנית כמו sources אך משתמש בדקורטור `@destination`.

```python
# destinations/prod_kafka.py
from reflowfy import destination, kafka_destination

@destination("prod_kafka")
def prod_kafka(**overrides):
    return kafka_destination(bootstrap_servers="kafka:9092", topic="output", **overrides)
```

## transformations/

factory טרנספורמציות לשימוש חוזר, מעוטרות עם `@transformation`.

```python
# transformations/clean_names.py
from reflowfy import transformation

@transformation("clean_names")
def clean_names(**overrides):
    return CleanNamesTransformation(**overrides)
```

## queries/

קובצי תבנית Jinja2 (`.json` או `.j2`) לשאילתות עם פרמטרים. מופנים בתצורות מקור כ-`query_file="queries/users.json"`.

## .env

כל משתני הסביבה עבור המחסנית. אין לשמור סודות בגיט — יש להשתמש ב-Docker secrets או במנהל סודות בסביבת ייצור.

```bash
# .env
ELASTIC_URL=http://localhost:9200
KAFKA_BOOTSTRAP_SERVERS=kafka:9092
POSTGRES_URL=postgresql://postgres:postgres@localhost:5432/reflowfy
```
