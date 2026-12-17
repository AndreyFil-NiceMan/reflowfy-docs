---
sidebar_position: 7
---

# reflowfy validate

Load the project the way the services do and report what is broken.

## Usage

```bash
reflowfy validate
```

Run it from the project root. It imports every file under the project's `pipelines/`,
`sources/`, `destinations/` and `transformations/` folders, as the API, the manager and the
workers do at startup, then prints:

- `✓ <name>` for each pipeline that registered;
- `✗ <problem>` for each problem found.

A problem is one of:

- a file that fails to import (a syntax error, a missing import, a duplicate transformation
  name);
- a pipeline whose construction raised (its `__init__` failed, so it is not registered);
- two pipeline classes with one pipeline name. The first one found stays registered, the other
  is ignored, and the services log `pipeline_name_conflict`;
- a pipeline declaring a parameter named like one of its run route's own (`mode`, `rate_limit`,
  `record_rate_limit`, `body`). It gets no API route; rename the parameter;
- a schedule whose params the pipeline refuses (a missing required value, a wrong type, or an
  undeclared key, often a typo of a declared one). Each time it fires, the run would fail to
  start.

## Exit codes

| Code | When |
|---|---|
| `0` | Every file loaded and at least one pipeline registered. |
| `1` | A problem was found, or no pipeline was found (not a Reflowfy project?). |

## Example

```
✓ orders_sync
✓ user_sync
✗ /home/me/orders/src/pipelines/legacy.py: ImportError: cannot import name 'old_helper' from 'helpers'
✗ pipeline name 'orders_sync' is used by 2 classes: pipelines.orders.OrdersSync, pipelines.orders_v2.OrdersSync
✗ pipeline 'daily_report' schedule 'nightly' cannot run: undeclared parameter(s) ['scpoe']

❌ 3 problem(s) found
```

## In CI

`reflowfy validate` needs no Docker, Kafka or database. Run it before `reflowfy build` or a
deploy:

```bash
reflowfy validate && reflowfy build
```

The services do not stop on these problems: a pipeline that failed to load is just missing
from the API's routes. The API's `GET /pipelines` lists the same problems under `problems`.

[`reflowfy test`](./test.md) fails on a file that does not import and on a duplicate name too,
and warns about a pipeline that fails to construct. [`reflowfy check`](./check.md) is
different: it shows the health of a deployed cluster and does not look at your project.
