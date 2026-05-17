---
sidebar_position: 2
---

# Quick Start

Get a pipeline running in under 5 minutes.

## 1. Create a Project

```bash
reflowfy init my_project
cd my_project
```

This generates:

```
my_project/
├── pipelines/
│   └── my_pipeline.py
├── sources/
├── destinations/
├── transformations/
├── .env
└── docker-compose.yml
```

## 2. Look at the Sample Pipeline

`pipelines/my_pipeline.py` is pre-generated and ready to run:

```python
from reflowfy import AbstractPipeline, console_destination, mock_source

class MyPipeline(AbstractPipeline):
    name = "my_pipeline"

    def define_source(self, runtime_params):
        return mock_source(data=[
            {"id": 1, "name": "Alice"},
            {"id": 2, "name": "Bob"},
        ])

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return console_destination()
```

## 3. Test Locally (No Docker Required)

```bash
reflowfy test my_pipeline
```

Output:

```
================================================================================
📤 CONSOLE DESTINATION - Sending 2 records
================================================================================

Record 1:
{
  "id": 1,
  "name": "Alice"
}

Record 2:
{
  "id": 2,
  "name": "Bob"
}
```

## 4. Run the Full Stack

Start the full distributed stack (requires Docker):

```bash
reflowfy run --build
```

This starts: API, ReflowManager, Kafka, PostgreSQL, and Workers via Docker Compose.

## 5. Trigger a Pipeline via HTTP

```bash
curl -X POST http://localhost:8001/run \
  -H "Content-Type: application/json" \
  -d '{
    "pipeline_name": "my_pipeline",
    "runtime_params": {}
  }'
```

Response:

```json
{
  "execution_id": "abc123",
  "status": "dispatched"
}
```

## Next Steps

- [Project Structure](/getting-started/project-structure) — understand what each folder is for
- [Core Concepts: Pipelines](/core-concepts/pipelines) — learn the full pipeline API
- [Sources Reference](/sources/elasticsearch) — connect to real data
