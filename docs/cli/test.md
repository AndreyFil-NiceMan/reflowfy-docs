---
sidebar_position: 7
---

# reflowfy test

Run a pipeline in your terminal, with no Docker, Kafka or database, and see what each step did.

`reflowfy test` plans the pipeline, fetches a capped sample from its **real** source, and runs
each job through the same per-job code a worker uses: transformations, the destination's health
check and the send. It prints a report per step (`5 → 3 records (-2)`) and exits non-zero when
the run fails, so it can gate CI.

## Usage

```bash
reflowfy test PIPELINE [OPTIONS]
```

`PIPELINE` is a pipeline name (`my_pipeline`) or a file path (`src/pipelines/my_pipeline.py`).
Run it from the project root: the project's pipelines are discovered as the services do. With a
path, only that file's pipelines are offered; when the file defines several, you pick one
(with `--no-input` that is an error, exit 2: name the pipeline instead).

## Options

| Option | Default | Description |
|---|---|---|
| `-l`, `--limit N` | `100` | Maximum records fetched. Must be 1 or more. For a `PushPipeline` it caps the pushed records of the whole run; when it cuts them, a yellow warning says how many are previewed and that production runs them all (`--limit 100: previewing the first 100 of 250 pushed records; production runs all 250`). Raise `-l` to preview every record. |
| `--dry-run` | off | Print the records instead of sending them. Everything else (including the source read) is real, and the messages a send would make are still built (Kafka keys, headers and values; per-record API URLs; each routed group), so a template naming a missing field or a record that is not JSON fails the dry run as it would fail the send. |
| `-v`, `--verbose` | `0` | `-v` adds step timings, the runtime params, full tracebacks and the project discovery logs; `-vv` also prints every record and the full source and destination repr (`-v` and below truncate it). |
| `-p`, `--param KEY=VALUE` | | Set a parameter. Repeatable. Credential-named values (`api_token`, `password`, ...) and URL passwords are masked everywhere the command prints them, `--json` and `-v` included. |
| `--no-input` | off | Never prompt; fail (exit 2) if a required parameter is missing, or if the file holds several pipelines. |
| `--json` | off | Write a machine-readable report to stdout. |
| `--fail-fast` | off | For a run of several jobs (a `PushPipeline`), stop at the first failed job and exit non-zero. |
| `--follow-starts` / `--no-follow-starts` | follow | Run the pipelines a job starts (`start_pipeline`, `pipeline_destination`) at the call, or only list them. |
| `--save-fixture PATH` | | Record this run to a fixture file. Never sends. |
| `--fixture PATH` | | Replay a fixture offline and compare with its expected output. |
| `--update-fixture` | off | With `--fixture`: rewrite the expected output from the saved input. |
| `--redact FIELD` | | With `--save-fixture`: mask these fields (key or dotted path; comma-separated or repeated). |
| `--ignore FIELD` | | With `--save-fixture`: leave these fields out of the comparison (e.g. a timestamp). |
| `--freeze-step STEP` | | With `--save-fixture`: save this step's output and replay it instead of running the step (for calls that cannot be recorded). |
| `--max-body-kb N` | `256` | With `--save-fixture`: largest HTTP response stored. |

## Examples

```bash
# Interactive: prompts for parameters
reflowfy test my_pipeline

# Scripted: no prompts, parameters on the command line, no send
reflowfy test orders --no-input -p region=eu -p since=2026-12-01 --dry-run

# A whole small source, with timings
reflowfy test orders -l 100000 -v

# A pipeline file instead of a name
reflowfy test src/pipelines/orders.py

# A PushPipeline: records are a JSON parameter
reflowfy test enrich_orders -p 'records=[{"id": 1}, {"id": 2}]'

# For CI or a script: JSON report on stdout
reflowfy test orders --no-input --json -p region=eu > report.json
```

## Parameters

Every parameter not given with `-p` is prompted for; the prompt shows its default, and Enter
accepts it. With `--no-input`, or when stdin ends, defaults are used instead. **Scripts and CI
must pass `--no-input`**: a stdin that stays open (a CI step with no input attached) waits at the
first prompt forever.

- `-p key=value` is coerced to the parameter's declared type. A list or dict parameter takes
  JSON (`-p 'tax_rates={"eu": 0.2}'`); a list also accepts `1,2` or `1 2` (as strings). A value
  of the wrong type exits with code 2 and `--param <name>: ...`, showing the value you typed
  (`Parameter 'limit_rows' must be integer, got 'abc'`); a credential-named parameter's value is not shown. The plain-list form is a CLI
  convenience: `/run` and `reflowfy.testing.run_pipeline` require a real list.
- A key the pipeline does not declare is an error (exit 2) when the pipeline declares
  parameters, with a hint for a close name:
  `❌ --param regoin: not a parameter of orders — did you mean 'region'?`. A pipeline that
  declares no parameters still gets every `-p` key, with a warning.
- An empty value (`-p limit=`) is accepted only for a string parameter. For an int, float,
  bool, list or dict parameter it exits 2 (`empty value for an integer parameter; leave the
  --param out to use the default`).
- `-p records=...` is only for a `PushPipeline`. On any other pipeline it is an error (exit 2):
  that pipeline reads its records from its own source.
- `records` is a list. One JSON object (`-p 'records={"id": 1}'`) exits 2 with
  `--param records: one JSON object, but records is a list; wrap it: -p 'records=[{"id": 1}]'`,
  as `/run` and `reflowfy.testing` refuse it. (It used to become a one-record list.) The
  plain-list forms are unchanged: `-p records=1,2,3`, and objects separated by commas.
- A JSON list that does not parse (`[{"a": 1}, {"b"`) is refused, not split at its commas, and
  the error says where it breaks: `not valid JSON (Expecting ':' delimiter at character 16)`.
  A `dict` parameter whose JSON does not parse (`-p 'filters={"a": 1'`) says where it breaks the
  same way, instead of `must be object`.
- `--no-input` uses defaults and fails on a missing required parameter. Use it in scripts and CI.
- At a prompt for an optional parameter with no default, Enter leaves it unset.
- When stdin runs out without `--no-input` (a script, `< /dev/null`), the prompts stop and the
  run goes on as `--no-input` does: defaults are used and a missing required parameter exits 2.
  A yellow note says so. That only works when stdin actually ends: pass `--no-input` in scripts.
- When stdin is open but not a terminal (a script, an agent's shell, CI), the first prompt prints
  a one-time yellow line: `Reading answers from stdin, which is not a terminal`, naming
  `--no-input` and `-p`. So a run that waits there shows why.

**Choices and the arrow-key picker.** A parameter with choices (a `Literal[...]` type), and the
pipeline itself when a file defines several, are picked from a menu: ↑/↓ (or `k`/`j`) move,
Home/End jump, a digit jumps to that row, Enter picks, Esc cancels. The menu appears only when
both stdin and stdout are a terminal; piped input and CI get the typed prompt, which also accepts
a row number. Set `REFLOWFY_NO_MENU=1` to always use the typed prompt. `-p` and `--no-input`
never open it.

## What it runs

1. Discovers the project's pipelines and finds yours. The command fails (exit 1) when a project
   file fails to import or two pipeline classes share one name, whichever pipeline you test:
   the services would load the project the same way. A pipeline whose class fails to construct
   is not registered and is only a warning here (it may need settings this machine lacks). If
   yours is "not found", check that it can be built. [`reflowfy validate`](./validate.md) lists
   every such problem.
2. Resolves the parameters and plans the jobs as the manager would, including the check that
   each job's source can be rebuilt by a worker (`SourceRoundTripError`, and the
   `literal_secret_serialized` warning for a credential written into the source's config; see
   [Custom sources](../sources/custom-sources.md#the-config-round-trip)). A `PushPipeline` previews one
   report per job (`Job 1/3: 100 record(s)`), whose source line shows the record count
   (`StaticSource(100 records)`), not the records. A `define_jobs` written as a generator shows as
   `🔌 Source: jobs planned by OrdersPipeline.define_jobs`. Hooks see the same reserved keys a worker job has
   (batch 1 of 1, a first attempt).
3. Fetches up to `--limit` records, applies each transformation and reports records in and out,
   skips with their reasons (`SkipRecord`), steps declined by `should_apply_transformation`, and
   a job dropped with `SkipJob`.
4. Health-checks and sends to the real destination, unless `--dry-run`. A job whose
   transformations dropped every record sends nothing and is not health-checked, as on a worker.

`reflowfy test` does not apply the pipeline's `rate_limit` or `record_rate_limit` (attributes,
`define_rate_limit` / `define_record_rate_limit`): it runs each job once, as fast as it can.
Rate limits are applied by the manager and the workers; see
[Rate limits](../operations/executions.md#rate-limits).

An optional destination of a `fan_out` (`fan_out(d1, d2, optional=[d2])`) that fails does not
fail the job, as on a worker, but it is reported: a yellow line under the job names the failed
destinations, and the final line reads `records sent, but N optional destination(s) failed`.

`reflowfy test` reads the **real** source and lets any outside call a step makes go through.
If the source or an API is unreachable, it fails with that error. For an offline check, use
`reflowfy.testing.run_pipeline(records=...)` in pytest (see
[Testing pipelines](../testing/testing-pipelines.md)) or replay a fixture.

So prove the logic offline with `run_pipeline(records=...)`, and point `reflowfy test` at the
real service, or a local stub, for the end-to-end read: let the source take its base URL from an
environment variable (`SHOP_API_URL`) so a stub can stand in. A fixture is recorded with
`--save-fixture` against a reachable source; it cannot be written by hand. If you could not run
it against the real source, say so.

A failing step names itself, the record's position and the line. Its `Where:` list shows the
frames of your code (and of installed packages it called), not the framework's or the standard
library's (`asyncio.to_thread`, the thread pool), so the first line is yours. A batch step that raises
`SkipRecord` fails with a yellow line saying what to do instead: filter the record out of the
list, or raise `SkipJob` (see [Skipping](../core-concepts/skipping.md)). A failing per-record route
(a `@destination(per_record=True)` function) shows `RecordDestinationError` with the
destination, the record's position and, below it, the function's own exception as the cause.

**A failed job stops the batch.** When a plan has several jobs (for example `docs_per_job` on a
source) and one fails, `reflowfy test` stops at that job and does not run the rest. If the plan
had more jobs, a yellow line under the failure says so:
`stopped at this job: the plan's later jobs were not run (production runs every job)`, and
`--json` adds `"jobs_not_run": true` to that batch. Checking for more jobs only plans them; it
fetches nothing.

The final line names the steps that skipped records, for example
`5 records processed, 2 skipped (record_type: 1, my_step: 1)`, and ends
`, N job(s) dropped by SkipJob` when jobs were dropped (the `skipped` count is records, not jobs). Logs are plain text (set
`LOG_JSON=true` in your shell for JSON) and use the same events as the worker, so
`LOG_DESTINATION=elastic` ships a CLI run's logs too, as `service.name: cli`.

## Exit codes

| Code | When |
|---|---|
| `0` | The run succeeded. Also when every record was skipped: read the step lines and the final `N records processed, M skipped`, not only the exit code. |
| `0` | A `PushPipeline` run where only some jobs failed (reported in yellow). Add `--fail-fast` to make that `1`. |
| `1` | The run failed (any failure of a single-job run), a fixture did not match, a started pipeline failed, a project file failed to import, or two pipelines share a name. |
| `1` | A `PushPipeline` run where every job failed, or any failed job with `--fail-fast`. |
| `2` | A usage error: bad `-p` (a wrong type, an empty value for a non-string parameter, an undeclared key, `records` on a pipeline that is not a `PushPipeline`), missing required parameter with `--no-input` (or when stdin runs out), a file with several pipelines and `--no-input`, `--limit` below 1, `--update-fixture` without `--fixture`. |

## JSON output

With `--json`, stdout holds only the report; everything else (logs, anything the pipeline
prints, `console_destination` output, the command's own progress lines) goes to stderr.
A run that fails before the report (a required parameter missing with `--no-input`, a pipeline
that is not found) exits non-zero with stdout empty and the reason on stderr, so read both.

```json
{
  "pipeline": "orders",
  "params": {"region": "eu"},
  "limit": 100,
  "dry_run": true,
  "batches": [
    {
      "label": "...",
      "jobs": 1,
      "records_fetched": 5,
      "records_out": 3,
      "records_skipped": 2,
      "sent": false,
      "sent_count": 0,
      "records_sent": 0,
      "destinations_failed_optional": 0,
      "jobs_dropped": [],
      "started_pipelines": [],
      "steps": [
        {"name": "drop_cancelled", "records_in": 5, "records_out": 3, "mode": "per_record",
         "duration_ms": 1.2, "records_skipped": 2, "skip_reasons": {"cancelled": 2}}
      ],
      "ok": true,
      "tree_ok": true
    }
  ],
  "records_out": 3,
  "records_skipped": 2,
  "no_data": false,
  "ok": true
}
```

`no_data` is true when the source returned nothing (no record fetched, no job dropped by
`SkipJob`, nothing failed). Without `--json` the command then ends with
`⚠️ Source returned no data: 0 records fetched, nothing was sent` instead of
`✅ Test complete`, and exits 0, as the manager completes such a run with `no_data: true`.

`sent_count` counts sends (one per job that reached its destination); `records_sent` counts
the records sent; `destinations_failed_optional` counts the optional `fan_out` destinations
that failed. A batch's `ok` is that batch alone; `tree_ok` is true when the batch and every
pipeline it started succeeded. The top-level `ok` is false when any batch's `tree_ok` is false.
The exit code does not always follow it: a `PushPipeline` preview where only some jobs failed
has `ok: false` and exits 0. It exits 1 with `--fail-fast`, when every job failed, or when a
single-job run failed (see [Exit codes](#exit-codes)).

A step's `mode` is `sync`, `async`, `per_record`, `skipped` (declined by
`should_apply_transformation`), `validate` (the `record_type` check) or `route` (a per-record
destination). A batch may also carry `error`, `children` (followed runs), `start_notes`, and
`jobs_not_run: true` when a failed job stopped it before the plan's later jobs ran.

## Pipelines started by a job

When a job calls `start_pipeline(...)` or sends to a `pipeline_destination(...)`, `reflowfy test`
runs the started pipeline **right there**, as a nested preview indented under the call:

```
↳ start_pipeline → enrich_orders (depth 1, 42 records)
```

The child gets what the manager would give it (its defaults plus the records), the real depth
limit applies, and a child's failure fails the command. The batch that started it then ends
with `✗ started pipeline enrich_orders failed (depth 1); see above`. A note that a followed
run's time does not count toward a per-record timeout appears once, and only when a start is
followed. Where production would behave
differently, a yellow note says so: several calls merged into one run, or no run at all because
the job failed or was dropped. `--no-follow-starts` only lists them
(`→ would start enrich_orders (42 records, params …)`).

See [Chaining pipelines](../operations/chaining.md).

## Fixtures: record once, replay offline

A fixture is a JSON file holding a run's input (params, jobs), the answers to its outside calls
(HTTP, source calls, frozen step outputs) and the expected output.

```bash
# Record against the real source (nothing is sent)
reflowfy test orders -p region=eu --save-fixture tests/fixtures/orders_eu.json \
  --redact auth.token,customer.email --ignore processed_at

# Replay offline and compare
reflowfy test orders --fixture tests/fixtures/orders_eu.json

# After an intended change: rewrite the expected output, then review the diff
reflowfy test orders --fixture tests/fixtures/orders_eu.json --update-fixture
```

- The expected output is computed by replaying the fixture as saved (after `--redact`); if a
  second replay differs, recording fails and names the fields to `--ignore`.
- The file contains real data: review it before committing. Credential-named parameters, and
  credentials in the saved destinations and started-pipeline params, are masked without
  `--redact` (see [Testing pipelines](../testing/testing-pipelines.md#recorded-fixtures)).
- Every file in `tests/fixtures/` is also replayed by pytest (the `reflowfy[test]` plugin).
- Fixtures do not follow started pipelines.

More in [Testing pipelines](../testing/testing-pipelines.md).
