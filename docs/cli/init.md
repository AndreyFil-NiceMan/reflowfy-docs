---
sidebar_position: 1
---

# reflowfy init

Create a Reflowfy project: a uv project with a sample pipeline, example components, starter
tests, Dockerfiles, a Compose stack, a `.env`, and context for coding agents.

## Usage

```bash
reflowfy init [PATH] [--name NAME] [--lock/--no-lock] [--agent claude|opencode|both|none]
              [--docs-url URL]
```

## Arguments and options

| Argument / option | Default | Description |
|---|---|---|
| `PATH` | `.` | Directory to initialize (created if missing). |
| `--name NAME` | `my_pipeline` | Name of the sample pipeline (`src/pipelines/NAME.py`, `tests/test_NAME.py`). Must be a Python identifier and not a keyword. |
| `--lock` / `--no-lock` | `--lock` | Run `uv lock` to create `uv.lock`. If uv is not installed, or locking fails, init warns and goes on; run `uv lock` yourself later. |
| `--agent` | `both` | Write the coding-agent context for `claude`, `opencode` or `both`; `none` skips it. See [`reflowfy skill install`](./skill.md). |
| `--docs-url` | `$REFLOWFY_DOCS_URL` | The reflowfy-docs server's address; the agents read these pages from its `/mcp`. Without one, no MCP entry is written and init says so. |

## Examples

```bash
# A new directory
reflowfy init my_project
cd my_project

# The current directory
reflowfy init

# Name the first pipeline
reflowfy init my_project --name user_sync

# No agent files, no lock (e.g. offline)
reflowfy init my_project --agent none --no-lock
```

## What it creates

```
my_project/
├── src/
│   ├── pipelines/my_pipeline.py
│   ├── sources/example_source.py
│   ├── destinations/example_destination.py
│   ├── transformations/example_transform.py
│   └── queries/example_query.sql, example_query.json
├── tests/
│   ├── conftest.py
│   ├── test_my_pipeline.py
│   └── fixtures/
├── pyproject.toml
├── uv.lock                     (with --lock and uv installed)
├── Dockerfile.api
├── Dockerfile.reflow-manager
├── Dockerfile.worker
├── docker-compose.yml
├── .dockerignore
├── .gitignore                  (.env, .venv/, caches)
├── .env                        (mode 600, random POSTGRES_PASSWORD)
├── deploy/
│   └── values.yaml             (chart settings for reflowfy deploy, all commented out)
├── AGENTS.md                   (with --agent)
├── CLAUDE.md                   (claude or both)
├── .mcp.json                   (claude or both: the reflowfy-docs MCP server)
├── opencode.json               (opencode or both: the same, for OpenCode)
└── .claude/skills/reflowfy/    (SKILL.md; claude or both, .opencode/skills/reflowfy/ for opencode)
```

Each folder under `src/` gets an `__init__.py`. See [Project Structure](../getting-started/project-structure.md)
for what each part is for.

- **The sample pipeline** reads 500 generated users from `mock_source`, filters, transforms and
  prints them with `console_destination`. Its steps are `@transformation` functions and its
  parameters a `RuntimeParams` TypedDict, so it is the pattern to copy.
- **Starter tests** run the sample pipeline with `reflowfy.testing` and show how to mock HTTP
  calls and record fixtures. Run them with `uv run pytest`.
- **`pyproject.toml`** lists `reflowfy>=<installed version>` and sets `package = false` (your
  code under `src/` is loaded from `PYTHONPATH`, not installed). Its `dev` group brings the test
  tools (`reflowfy[test]`); the images leave that group out. It also turns on
  [type checking](#type-checking).
- **The Dockerfiles** are uv-only: they build `FROM` the Reflowfy base image, run
  `uv sync --locked` against your `pyproject.toml` / `uv.lock`, copy `src/`, and run as user
  `10001` (group `0`). See [Docker Compose](../deployment/docker-compose.md).

## Type checking

`pyproject.toml` has a `[tool.pyright]` section, so mistakes in a pipeline show up as you type.
VS Code reads it with its Python extension. In a terminal, run `uv sync` once and then:

```bash
uvx pyright
```

It reports a hook with no `return`, a plain function listed as a step, and a setting of the wrong
type (`rate_limit = "5"`). The generated hooks have `@override` (from `typing_extensions`), so a
misspelled hook is reported too. Keep `@override` on the hooks you add.

A type checker cannot see that `ratelimit = 5` was meant to be `rate_limit`, because Python accepts
any name on a class. [`reflowfy validate`](./validate.md) and `reflowfy test` stop on that one.

A project made before this section existed can copy it:

```toml
[tool.pyright]
include = ["src", "tests"]
extraPaths = ["src"]
venvPath = "."
venv = ".venv"
typeCheckingMode = "standard"
```

## Running it again

`init` is safe to rerun in an existing project: it creates only what is missing and prints
`Kept existing …` for files you already have. `.env`, `deploy/values.yaml`, `pyproject.toml`, the Dockerfiles,
`AGENTS.md` and `CLAUDE.md` are never overwritten. The skill folder is refreshed, and the
`reflowfy-docs` entry is added to `.mcp.json` / `opencode.json` only where it is missing.

When a file cannot be written, `init` says which one and exits with code 1.

## Next steps

```bash
cd my_project
reflowfy test my_pipeline --dry-run   # no Docker, fastest loop
uv run pytest
reflowfy run --build                  # the full local stack
```

Fill in `.env` (Kafka, registry, database) when you are ready to deploy, and
[`deploy/values.yaml`](./deploy.md#your-own-chart-settings) for disk, memory, CPU and KEDA; nothing
before that needs them. Commit `deploy/values.yaml`, `pyproject.toml` and `uv.lock`: the images need
the last two. `.gitignore` keeps `.env` out.
