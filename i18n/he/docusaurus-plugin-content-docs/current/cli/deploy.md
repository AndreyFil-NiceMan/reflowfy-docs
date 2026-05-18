---
sidebar_position: 5
---

# reflowfy deploy

פריסת ה-stack של Reflowfy ל-OpenShift או Kubernetes.

## שימוש

```bash
reflowfy deploy
```

## דרישות מקדימות

1. הגדר את `.env` עם פרטי ה-registry ואשכול שלך:

```bash
REGISTRY=ghcr.io/myname
dataset=my-project
KAFKA_BOOTSTRAP_SERVERS=prod-kafka:9092
POSTGRES_URL=postgresql://user:pass@postgres:5432/reflowfy
```

2. היה מאומת ל-container registry שלך:

```bash
docker login ghcr.io
```

3. ודא ש-`kubectl` או `oc` מוגדרים עם גישה לאשכול.

## מה הפקודה עושה

1. בונה תמונות Docker
2. דוחפת תמונות ל-registry המוגדר
3. מחילה מניפסטים של Kubernetes/OpenShift (Deployment, Service, KEDA ScaledObject)
4. מזריקה באופן דינמי את הקוד מ-`pipelines/`, `sources/`, `destinations/`, `transformations/` לתוך הקונטיינרים

## דוגמה

```bash
reflowfy build
reflowfy deploy
```

לאחר הפריסה, הפעל pipelines דרך כתובת ה-ReflowManager המוגדרת באשכול שלך.
