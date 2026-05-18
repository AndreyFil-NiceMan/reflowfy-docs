---
sidebar_position: 4
---

# טרנספורמציות

טרנספורמציה היא **שלב עיבוד אצווה** המופעל על רשומות בין המקור ליעד. הטרנספורמציות רצות לפי הסדר — כל אחת מקבלת את הפלט של הקודמת.

## הגדרת טרנספורמציה

צור תת-מחלקה של `BaseTransformation` וממש את `apply()`:

```python
from reflowfy.transformations.base import BaseTransformation

class UppercaseNames(BaseTransformation):
    name = "uppercase_names"

    def apply(self, records, runtime_params):
        for record in records:
            if "name" in record:
                record["name"] = record["name"].upper()
        return records
```

## טרנספורמציות לשימוש חוזר עם `@transformation`

השתמש בדקורטור לפונקציות factory:

```python
# transformations/clean_names.py
from reflowfy import transformation
from reflowfy.transformations.base import BaseTransformation

class CleanNamesTransformation(BaseTransformation):
    name = "clean_names"

    def apply(self, records, runtime_params):
        for r in records:
            if "name" in r:
                r["name"] = r["name"].strip().title()
        return records

@transformation("clean_names")
def clean_names(**overrides):
    return CleanNamesTransformation(**overrides)
```

שימוש בתוך `define_transformations()`:

```python
def define_transformations(self, records, runtime_params):
    return [clean_names()]
```

## טרנספורמציות מותנות

הפעל טרנספורמציות בהתבסס על פרמטרי זמן ריצה או תוכן רשומות:

```python
def define_transformations(self, records, runtime_params):
    transforms = [clean_names()]
    if runtime_params.get("uppercase"):
        transforms.append(uppercase_names())
    if len(records) > 5000:
        transforms.append(chunk_large_payloads())
    return transforms
```

## הקשר זמן ריצה ב-`apply()`

מילון `runtime_params` המועבר ל-`apply()` מכיל הן פרמטרים שסופקו על ידי המשתמש והן מטא-נתוני הרצה:

| מפתח | תיאור |
|---|---|
| `execution_id` | מזהה ייחודי עבור הרצת פייפליין זו |
| `batch_id` | מזהה המשימה/האצווה הנוכחית |
| `pipeline_name` | שם הפייפליין הרץ |
| `dry_run` | `True` אם זוהי הרצת בדיקה |

## סדר הטרנספורמציות

הטרנספורמציות רצות לפי הסדר שמוחזר על ידי `define_transformations()`. הפלט של כל טרנספורמציה הוא הקלט של הבאה. אם טרנספורמציה מחזירה רשימה ריקה, הטרנספורמציות הבאות מקבלות רשימה ריקה.
