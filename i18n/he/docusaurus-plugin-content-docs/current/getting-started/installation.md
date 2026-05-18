---
sidebar_position: 1
---

# התקנה

## דרישות

- Python 3.10+
- pip or uv

## התקנה

```bash
pip install reflowfy
```

או עם uv:

```bash
uv add reflowfy
```

## אימות

```bash
reflowfy --help
```

פלט צפוי:

```
Usage: reflowfy [OPTIONS] COMMAND [ARGS]...

  Reflowfy CLI Tool for easy deployment and management.

Options:
  --help  Show this message and exit.

Commands:
  build   Build Docker images for the project.
  check   Check if required services are running.
  deploy  Deploy the project to OpenShift/Kubernetes.
  init    Initialize a new Reflowfy project.
  new     Scaffold new Reflowfy components.
  run     Start the Reflowfy stack using Docker Compose.
  test    Run a pipeline locally for testing.
```

## תלויות אופציונליות

התקן תוספות בהתאם למקורות וליעדים שלך:

| תוספת | מתי להשתמש |
|---|---|
| `reflowfy[elasticsearch]` | בשימוש ב-`ElasticSource` |
| `reflowfy[sql]` | בשימוש ב-`SqlSource` |
| `reflowfy[s3]` | בשימוש ב-`S3Source` |
| `reflowfy[kafka]` | בשימוש ב-`KafkaDestination` |

```bash
pip install "reflowfy[elasticsearch,kafka]"
```
