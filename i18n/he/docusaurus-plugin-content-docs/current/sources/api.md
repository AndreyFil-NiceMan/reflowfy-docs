---
sidebar_position: 3
---

# מקור HTTP API (עם דפדוף)

`PaginatedAPISource` שולף נתונים מממשקי REST API עם תמיכה מובנית במספר סגנונות דפדוף: **offset**, **page**, **cursor**, ו-**Link header**.

## ייבוא

```python
from reflowfy import paginated_api_source
# or
from reflowfy.sources.api import PaginatedAPISource
```

## תצורה

| פרמטר | סוג | ברירת מחדל | תיאור |
|---|---|---|---|
| `base_url` | `str` | required | כתובת ה-API הבסיסית |
| `endpoint` | `str` | required | נתיב נקודת הקצה של ה-API |
| `method` | `str` | `"GET"` | שיטת HTTP |
| `pagination_type` | `str` | `"offset"` | `offset`, `page`, `cursor`, או `link` |
| `page_size` | `int` | `100` | רשומות לכל דף |
| `auth_type` | `str` | `None` | `bearer`, `apikey`, או `basic` |
| `auth_token` | `str` | `None` | טוקן או פרטי גישה |
| `headers` | `dict` | `{}` | כותרות HTTP מותאמות אישית |
| `data_key` | `str` | `"data"` | מפתח התגובה המכיל את הרשומות |
| `total_key` | `str` | `"total"` | מפתח התגובה המכיל את הסך הכולל |
| `timeout` | `float` | `30.0` | פסק זמן לבקשה בשניות |
| `health_check_enabled` | `bool` | `True` | בדיקת קישוריות לפני הרצה |

## דוגמה לדפדוף Offset

```python
from reflowfy import AbstractPipeline, paginated_api_source, console_destination

class UsersPipeline(AbstractPipeline):
    name = "api_users"

    def define_source(self, runtime_params):
        return paginated_api_source(
            base_url="https://api.example.com",
            endpoint="/users",
            pagination_type="offset",
            page_size=100,
            auth_type="bearer",
            auth_token="my-api-token",
            data_key="users",
            total_key="total_count",
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return console_destination()
```

## דוגמה לדפדוף Cursor

```python
paginated_api_source(
    base_url="https://api.example.com",
    endpoint="/events",
    pagination_type="cursor",
    cursor_param="after",
    cursor_response_key="next_cursor",
    page_size=200,
)
```

## סוגי אימות

```python
# Bearer token
paginated_api_source(..., auth_type="bearer", auth_token="my-token")

# API key header
paginated_api_source(..., auth_type="apikey", auth_token="my-key")

# Basic auth (user:password)
paginated_api_source(..., auth_type="basic", auth_token="user:password")
```
