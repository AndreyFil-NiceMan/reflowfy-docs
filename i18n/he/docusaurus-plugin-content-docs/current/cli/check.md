---
sidebar_position: 6
---

# reflowfy check

בדיקה האם השירותים הנדרשים (Kafka, PostgreSQL, API) פועלים וניתנים להשגה.

## שימוש

```bash
reflowfy check
```

## דוגמה

```bash
reflowfy check
```

פלט כאשר כל השירותים פועלים:

```
✅ Kafka is reachable at kafka:9092
✅ PostgreSQL is reachable at localhost:5432
✅ ReflowManager API is up at http://localhost:8001
```

פלט כאשר שירות אינו פועל:

```
❌ Kafka is not reachable at kafka:9092
   → Is the stack running? Try: reflowfy run -d
```

## מתי להשתמש

הרץ `reflowfy check` לפני הפעלת pipelines כדי לאבחן בעיות חיבור מבלי לקרוא לוגים.
