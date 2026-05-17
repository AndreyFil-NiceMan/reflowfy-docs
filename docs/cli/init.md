---
sidebar_position: 1
---

# reflowfy init

Initialize a new Reflowfy project directory with sample pipelines, components, and Docker configurations.

## Usage

```bash
reflowfy init [PATH] [--name NAME]
```

## Arguments & Options

| Argument/Option | Default | Description |
|---|---|---|
| `PATH` | `.` (current directory) | Directory to initialize |
| `--name NAME` | `my_pipeline` | Name for the generated sample pipeline |

## Examples

```bash
# Initialize in a new directory
reflowfy init my_project
cd my_project

# Initialize in the current directory
reflowfy init

# With a custom first pipeline name
reflowfy init my_project --name user_sync
```

## What It Creates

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

## Next Step

```bash
cd my_project
reflowfy test my_pipeline
```
