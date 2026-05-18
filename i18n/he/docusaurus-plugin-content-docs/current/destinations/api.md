---
sidebar_position: 2
---

# יעד HTTP API (Webhooks)

`ApiDestination` שולח רשומות לנקודות קצה HTTP. תומך בבקשות בודדות או מקובצות, אימות, כותרות מותאמות, ניסיון חוזר, ובדיקות תקינות אופציונליות.

## ייבוא

```python
from reflowfy import api_destination
# or
from reflowfy.destinations.api import ApiDestination
```

## תצורה

| פרמטר | סוג | ברירת מחדל | תיאור |
|---|---|---|---|
| `url` | `str` | required | כתובת URL היעד |
| `method` | `str` | `"POST"` | שיטת HTTP (`POST`, `PUT`, `PATCH`) |
| `headers` | `dict` | `{}` | כותרות HTTP מותאמות אישית |
| `auth_type` | `str` | `None` | `bearer`, `apikey`, או `basic` |
| `auth_token` | `str` | `None` | טוקן או פרטי גישה |
| `timeout` | `float` | `30.0` | פסק זמן לבקשה בשניות |
| `batch_requests` | `bool` | `False` | שליחת כל הרשומות בבקשה אחת |
| `params` | `dict` | `None` | פרמטרי שאילתת URL |
| `body` | `dict` | `None` | שדות סטטיים הממוזגים לכל גוף בקשה |
| `retry_config` | `RetryConfig` | `None` | מדיניות ניסיון חוזר |
| `health_check_enabled` | `bool` | `True` | בדיקת נקודת הקצה לפני הרצה |

## בקשות לכל רשומה (ברירת מחדל)

כל רשומה נשלחת כבקשת POST נפרדת:

```python
from reflowfy import AbstractPipeline, paginated_api_source, api_destination

class WebhookPipeline(AbstractPipeline):
    name = "webhook_sync"

    def define_source(self, runtime_params):
        return paginated_api_source(
            base_url="https://source-api.example.com",
            endpoint="/records",
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return api_destination(
            url="https://webhook.example.com/ingest",
            method="POST",
            auth_type="bearer",
            auth_token="my-token",
            timeout=10.0,
        )
```

## בקשות מקובצות

שלח את כל הרשומות בגוף בקשה אחד:

```python
api_destination(
    url="https://api.example.com/bulk",
    batch_requests=True,
    headers={"X-Source": "reflowfy"},
)
```

## שדות גוף סטטיים

מזג שדות נוספים לכל גוף בקשה לצד הרשומה:

```python
api_destination(
    url="https://api.example.com/events",
    body={"source": "reflowfy", "version": "1"},
)
```

## עם מדיניות ניסיון חוזר

```python
from reflowfy.destinations.base import RetryConfig

api_destination(
    url="https://api.example.com/webhook",
    retry_config=RetryConfig(max_attempts=3, wait_seconds=1.5),
)
```
