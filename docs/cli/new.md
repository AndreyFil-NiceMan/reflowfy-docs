---
sidebar_position: 2
---

# reflowfy new

Scaffold new Reflowfy components — pipelines, sources, destinations, or transformations.

## Usage

```bash
reflowfy new pipeline NAME
reflowfy new source NAME
reflowfy new destination NAME
reflowfy new transformation NAME
```

## Subcommands

| Subcommand | Creates | Location |
|---|---|---|
| `pipeline NAME` | Pipeline class | `pipelines/NAME.py` |
| `source NAME` | `@source` factory | `sources/NAME.py` |
| `destination NAME` | `@destination` factory | `destinations/NAME.py` |
| `transformation NAME` | `@transformation` factory | `transformations/NAME.py` |

## Examples

```bash
# Create a new pipeline
reflowfy new pipeline user_sync
# → creates pipelines/user_sync.py with class UserSyncPipeline

# Create a reusable source
reflowfy new source production_elastic
# → creates sources/production_elastic.py

# Create a reusable destination
reflowfy new destination data_warehouse
# → creates destinations/data_warehouse.py

# Create a transformation
reflowfy new transformation flatten_json
# → creates transformations/flatten_json.py
```
