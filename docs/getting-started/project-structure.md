---
sidebar_position: 3
---

# Project Structure

After running `reflowfy init my_project`, you get:

```
my_project/
├── pipelines/          # Pipeline definitions (auto-registered)
├── sources/            # Reusable @source factory functions
├── destinations/       # Reusable @destination factory functions
├── transformations/    # Reusable @transformation factory functions
├── queries/            # Jinja2 query templates (e.g., Elasticsearch DSL)
├── .env                # Environment variables
└── docker-compose.yml  # Local dev stack
```

## pipelines/

Every Python file in this directory that defines a class with `name = "..."` is automatically discovered and registered. No `__init__.py` imports needed.

```python
# pipelines/user_sync.py
class UserSyncPipeline(AbstractPipeline):
    name = "user_sync"  # ← this triggers auto-registration
    ...
```

## sources/

Reusable pre-configured source factories decorated with `@source`. Import and call them inside `define_source()`.

```python
# sources/prod_elastic.py
from reflowfy import source, elastic_source

@source("prod_elastic")
def prod_elastic(**overrides):
    return elastic_source(url="http://es:9200", index="users", **overrides)
```

## destinations/

Same pattern as sources but using the `@destination` decorator.

```python
# destinations/prod_kafka.py
from reflowfy import destination, kafka_destination

@destination("prod_kafka")
def prod_kafka(**overrides):
    return kafka_destination(bootstrap_servers="kafka:9092", topic="output", **overrides)
```

## transformations/

Reusable transformation factories decorated with `@transformation`.

```python
# transformations/clean_names.py
from reflowfy import transformation

@transformation("clean_names")
def clean_names(**overrides):
    return CleanNamesTransformation(**overrides)
```

## queries/

Jinja2 template files (`.json` or `.j2`) for parameterized queries. Referenced in source configs as `query_file="queries/users.json"`.

## .env

All environment variables for the stack. Never commit secrets — use Docker secrets or a secrets manager in production.

```bash
# .env
ELASTIC_URL=http://localhost:9200
KAFKA_BOOTSTRAP_SERVERS=kafka:9092
POSTGRES_URL=postgresql://postgres:postgres@localhost:5432/reflowfy
```
