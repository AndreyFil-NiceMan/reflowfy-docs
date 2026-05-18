---
sidebar_position: 5
---

# מצבי הרצה

ל-Reflowfy שני מצבי הרצה: **מקומי** לפיתוח ו**מבוזר** לייצור.

## מצב מקומי

במצב מקומי, הפייפליין רץ בתהליך Python יחיד ללא Kafka או Kubernetes.

השתמש ב-`reflowfy test` להרצה מקומית:

```bash
reflowfy test my_pipeline --params '{"env": "dev"}'
```

**מה קורה:**
1. `fetch()` של המקור נקרא ישירות — מחזיר רשומות כרשימה
2. הטרנספורמציות מופעלות לפי הסדר
3. `send()` של היעד נקרא עם הרשומות הסופיות
4. התוצאות מודפסות למסוף (אם משתמשים ב-`ConsoleDestination`)

מתאים ל: פיתוח, CI, בדיקות יחידה, הרצות בדיקה.

## מצב מבוזר

במצב מבוזר, המחסנית המלאה המגובה ב-Kafka מעבדת מיליוני רשומות במקביל.

```
POST /run
  ↓
ReflowManager (port 8001)
  ↓ שליחה עם הגבלת קצב
Kafka Topic (reflow.jobs)
  ↓
Worker Pool (סקלציה אוטומטית עם KEDA)
  ↓ תוצאות נכתבות ל-PostgreSQL
```

**מה קורה:**
1. `split_jobs()` של המקור נקרא — מחזיר אובייקטי `SourceJob`
2. כל משימה עוברת הגבלת קצב ונשלחת לנושא Kafka בשם `reflow.jobs`
3. עובדים צורכים משימות, מפעילים טרנספורמציות, ושולחים ליעד
4. מצב ההרצה נעקב ב-PostgreSQL
5. KEDA מרחיב את העובדים מ-0 עד N בהתבסס על פיגור Kafka

הפעלת המחסנית המלאה:

```bash
reflowfy run --build   # בפעם הראשונה (בונה תמונות)
reflowfy run -d        # הפעלות עוקבות (ברקע)
```

הפעלת פייפליין:

```bash
curl -X POST http://localhost:8001/run \
  -H "Content-Type: application/json" \
  -d '{"pipeline_name": "my_pipeline", "runtime_params": {}}'
```

## בחירת מצב

| | מקומי | מבוזר |
|---|---|---|
| Kafka נדרש | לא | כן |
| Docker נדרש | לא | כן |
| סקלציה | תהליך יחיד | עובדים ללא הגבלה |
| מתאים ל | פיתוח, בדיקות, CI | ייצור, מערכי נתונים גדולים |
| פקודה | `reflowfy test` | `reflowfy run` + HTTP |
