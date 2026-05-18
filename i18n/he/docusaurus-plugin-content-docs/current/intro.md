---
sidebar_position: 1
---

# מבוא

**Reflowfy** הוא מסגרת עבודה לתנועה ולהמרת נתונים עם יכולת סקלציה אופקית.

הוא מאפשר לך לבנות פייפליינים שמביאים נתונים ממקורות (Elasticsearch, SQL, REST APIs, S3), מפעילים טרנספורמציות מותאמות אישית, ושולחים תוצאות ליעדים (Kafka, HTTP webhooks, console) — עם יכולת סקלציה למיליוני רשומות ומעלה, מבוססת Apache Kafka ו-KEDA autoscaling.

## למה Reflowfy?

| בעיה | פתרון Reflowfy |
|---|---|
| סקריפטי ETL מותאמים אינם ניתנים לסקלציה | עובדים מגובי Kafka מתרחבים מ-0 עד N באופן אוטומטי |
| ניהול רישום `__init__.py` מלא קוד שגרתי | רישום אוטומטי באמצעות metaclass — הגדר `name`, סיימת |
| קשה לבדוק פייפליינים באופן מקומי | מצב הרצה מקומי אינו דורש Kafka או Kubernetes |
| פריסת K8s מורכבת | `reflowfy deploy` מטפל בכל המחסנית |

## מושגי מפתח

- **Pipeline** — מחבר מקור לטרנספורמציות ליעד
- **Source** — מאיפה מגיעים הנתונים (Elasticsearch, SQL, API, S3)
- **Destination** — לאן הולכים הנתונים (Kafka, HTTP API, Console)
- **Transformation** — שלב עיבוד אצווה המופעל בין המקור ליעד

## ניווט מהיר

- **חדש ב-Reflowfy?** ← [התקנה](/getting-started/installation)
- **רוצה להבין איך זה עובד?** ← [מושגי ליבה](/core-concepts/pipelines)
- **מחפש מחבר ספציפי?** ← [עיון במקורות](/sources/elasticsearch) או [עיון ביעדים](/destinations/kafka)
- **צריך את ה-CLI?** ← [עיון ב-CLI](/cli/init)
