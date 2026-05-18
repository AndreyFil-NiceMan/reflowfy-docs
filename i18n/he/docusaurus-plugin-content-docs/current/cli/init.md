---
sidebar_position: 1
---

# reflowfy init

אתחול ספריית פרויקט Reflowfy חדשה עם pipelines לדוגמה, רכיבים והגדרות Docker.

## שימוש

```bash
reflowfy init [PATH] [--name NAME]
```

## ארגומנטים ואפשרויות

| ארגומנט/אפשרות | ברירת מחדל | תיאור |
|---|---|---|
| `PATH` | `.` (ספרייה נוכחית) | ספרייה לאתחול |
| `--name NAME` | `my_pipeline` | שם ה-pipeline לדוגמה שייווצר |

## דוגמאות

```bash
# Initialize in a new directory
reflowfy init my_project
cd my_project

# Initialize in the current directory
reflowfy init

# With a custom first pipeline name
reflowfy init my_project --name user_sync
```

## מה נוצר

```
my_project/
├── pipelines/
│   └── my_pipeline.py      ← sample pipeline
├── sources/
│   └── __init__.py
├── destinations/
│   └── __init__.py
├── transformations/
│   └── __init__.py
├── queries/
│   └── __init__.py
├── .env                    ← environment variables template
└── docker-compose.yml      ← local dev stack
```

## הצעד הבא

```bash
cd my_project
reflowfy test my_pipeline
```
