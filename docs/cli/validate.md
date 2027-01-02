---
sidebar_position: 8
---

# reflowfy validate

Load the project as the services do and list what is wrong with it, one line each. It runs
no pipeline and needs no Docker, so it fits a CI job before you build the images.

## Usage

```bash
reflowfy validate
```

Run it from the project root. It exits with code 1 when there is a problem, or when no pipeline
was found. In the wrong folder it says where the project is.

```
✓ orders
✗ src/pipelines/users.py: ModuleNotFoundError: No module named 'pandaz' (line 3)
✗ pipeline 'invoices': InvoicesPipeline.ratelimit has no effect; did you mean rate_limit? (if
it is a name of your own, start it with _)

❌ 2 problem(s) found
```

## What it reports

| Problem | What to do |
|---|---|
| A file that does not import | Fix the line it names. |
| A pipeline that cannot be built, such as one missing a hook | Implement the hook it names. For no steps, `define_transformations` returns `[]`. |
| Two pipelines with one name | Rename one. |
| A pipeline class with no `name` | Give it a `name`: a class without one is not registered. A class that other pipelines extend is a shared base and is not reported; start the name of an unused base with `_`. |
| A misspelled setting or hook, such as `ratelimit`, or a setting cut short after two words or more, such as `enable_duplicates` | Use the name it suggests. Python accepts any name on a class, so the setting would have no effect. |
| A parameter or schedule no run can satisfy | Fix the declaration it names. |
| A `define_parameters` that raises, or a `validate_parameters` that raises on the parameters of a schedule | Fix the line it names. The other pipelines are still checked. |

A name of your own that your code reads, such as `self.rate_limits["eu"]`, is not
reported. If another one is, start it with `_`.

The API returns the same list as `problems` in `GET /pipelines`. A pipeline whose `define_parameters`
raises when the API starts, for example because it reads its choices from a database that is down, has no
run route. The other pipelines are not affected. Once it is solved, restart the API. The services log a misspelled setting or a class with no name as `pipeline_code_problem`
when they start.

[`reflowfy test`](./test.md) makes the same checks before it runs a pipeline. It stops on a file
that does not import, on two pipelines with one name, and on a misspelled setting of the pipeline
you test.

## In your editor

A type checker finds many of these as you type. [`reflowfy init`](./init.md) turns it on for new
projects: see [Type checking](./init.md#type-checking).
