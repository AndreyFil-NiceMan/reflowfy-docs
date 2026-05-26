---
sidebar_position: 3
---

# Project Structure

After running `reflowfy init my_project`, you get:

```
my_project/
├── pipelines/          # Pipeline definitions
├── sources/            # Reusable @source
├── destinations/       # Reusable @destination
├── transformations/    # Reusable @transformation
├── queries/            # Jinja2 query templates
├── .env                # Environment variables
└── docker-compose.yml  # Local dev stack
```

## pipelines/

Every Python file in this directory that defines a class of `AbstractPipeline` or `IdbasedPipeline` is automatically discovered and registered.

```python
# pipelines/user_sync.py
class UserSyncPipeline(AbstractPipeline):
    ...

class UserSyncPipeline(IdbasedPipeline):
    ...
```

## sources/

Reusable pre-configured source factories decorated with `@source`. Import and call them inside `define_source()`.

```python
# sources/prod_elastic.py
from reflowfy import source, elastic_source

@source("prod_elastic")
def prod_elastic(selected_index, **overrides):
    return elastic_source(url="http://es:9200", index=selected_index, **overrides)
```

## destinations/

Same pattern as sources but using the `@destination` decorator.

```python
# destinations/prod_kafka.py
from reflowfy import destination, kafka_destination

@destination("prod_kafka")
def prod_kafka(selected_topic, **overrides):
    return kafka_destination(bootstrap_servers="kafka:9092", topic=selected_topic, **overrides)
```

## transformations/

Reusable transformation factories decorated with `@transformation`.

```python
from reflowfy import transformation

@transformation("add_display_name")
def add_display_name(records, runtime_params):
    for record in records:
        name = record.get("name", "")
        email = record.get("email", "")
        record["display_name"] = f"{name} <{email}>"
    return records
```

## queries/

Jinja2 template files (`.json` or `.j2`) for parameterized queries. Referenced in source configs as `query_file="queries/users.json"`.

## .env

All environment variables for the stack. 

```bash
# .env
KAFKA_BOOTSTRAP_SERVERS=kafka:9092
POSTGRES_URL=postgresql://postgres:postgres@localhost:5432/reflowfy
...
```
