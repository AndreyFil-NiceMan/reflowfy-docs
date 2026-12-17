---
sidebar_position: 9
description: "reflowfy skill install sets a project's coding agents up: the reflowfy skill, AGENTS.md, and the reflowfy-docs MCP server they read these pages from."
---

# reflowfy skill install and the docs server

Coding agents (Claude Code, OpenCode) read the pages of this site from the **reflowfy-docs
server**, over MCP. The Reflowfy package carries no copy of the pages: an agent always reads the
pages the server has now, and a docs fix reaches it without a new Reflowfy release.

- The **docs server** is this site deployed as one image in your cluster (see `deploy/openshift`
  in the docs repository): the site, and an MCP server at `/mcp`.
- `reflowfy skill install` sets a project's agents up: an `AGENTS.md`, the `reflowfy` skill, and
  the server's `/mcp` in their MCP config. `reflowfy init` does the same by default (`--agent`).

## The docs server

The image serves the site at `/`, the MCP server at `/mcp`, and `/healthz`. Its MCP tools:

| Tool | Input | Returns |
|---|---|---|
| `list_pages` | `section` (part of a sidebar section's name, optional) | every page: id, title, section, address, one-line description |
| `get_page` | `id`: a page id, its last part when unique, or a topic name (`pipeline`, `testing`) | the page's Markdown, starting with its title and an `> Online:` line giving its address |
| `search_docs` | `query`, `limit` (1-20, default 5) | the best-matching sections: page id, heading, address, passage |

A page id is its path on this site: `sources/sql` is [the SQL source page](../sources/sql.md).
The server also publishes `/llms.txt` (an index of the pages) and `/llms-full.txt` (every page in
one file) for agents that only fetch URLs.

Give its address once, in `REFLOWFY_DOCS_URL` or `--docs-url`. Each deployment has its own
address (its Route), so there is no default.

## reflowfy skill install

Write the agent context into an existing project:

```bash
reflowfy skill install [PATH] [--agent claude|opencode|both] [--docs-url URL] [--force]
```

| Argument / option | Default | Description |
|---|---|---|
| `PATH` | `.` | Project directory (must exist). |
| `--agent` | `both` | Which tool to write for: `claude`, `opencode` or `both`. |
| `--docs-url` | `$REFLOWFY_DOCS_URL` | The docs server's address (a trailing `/mcp` is accepted; a query string is kept). |
| `--force` | off | Also overwrite an existing `AGENTS.md` / `CLAUDE.md` and `reflowfy-docs` MCP entry. |

What it writes:

| File | `claude` | `opencode` | `both` |
|---|---|---|---|
| `AGENTS.md`: project rules and commands for any agent | yes | yes | yes |
| `CLAUDE.md`: one line, `@AGENTS.md`, so Claude Code reads `AGENTS.md` | yes | | yes |
| The skill: `SKILL.md`, the workflow, the rules and which page to read when | `.claude/skills/reflowfy/` | `.opencode/skills/reflowfy/` | `.claude/skills/reflowfy/` (OpenCode reads it too) |
| The `reflowfy-docs` MCP server | `.mcp.json` | `opencode.json` | both |

The MCP entries:

```json title=".mcp.json"
{"mcpServers": {"reflowfy-docs": {"type": "http", "url": "https://docs.example.com/mcp"}}}
```

```json title="opencode.json"
{"$schema": "https://opencode.ai/config.json", "mcp": {"reflowfy-docs": {"type": "remote", "url": "https://docs.example.com/mcp", "enabled": true}}}
```

- **The skill folder belongs to Reflowfy.** It is rewritten on every install: run
  `reflowfy skill install` again after upgrading Reflowfy to refresh it. A file in it that this
  version does not ship is **removed** (the `docs/` pages and the `references/` folder earlier
  releases copied there). Don't keep your own files there.
- **`AGENTS.md` and `CLAUDE.md` are yours.** They are written only when missing, so you can edit
  them; `--force` replaces them.
- **`.mcp.json` and `opencode.json` are shared.** The `reflowfy-docs` entry is added beside your
  other servers and settings; an existing `reflowfy-docs` entry is kept unless `--force`. A file
  that is not valid JSON is left alone, with a warning. The command prints `📚 Docs: <address>/mcp`
  only when every config now points at that address; otherwise it warns `Not pointed at …`, since
  your agents may still read another server.
- **No address, no entry.** Without `--docs-url` or `REFLOWFY_DOCS_URL` the skill and
  `AGENTS.md` are still written, but no MCP entry, and the command says so. Run it again with the
  address.
- **`/mcp` goes on the path.** A query string stays after it:
  `--docs-url "https://docs.example.com/docs?token=x"` writes
  `https://docs.example.com/docs/mcp?token=x`.
- **An address with a credential** (a `user:password@` part, or a credential-named query value
  such as `?token=` or `?api_key=`) is written to `.mcp.json` / `opencode.json` **as given**,
  since the server needs it, but the terminal shows it masked (`***`), and the command warns that
  those files are usually committed. Prefer an address without one.

The command reports each file it wrote and the server the agents read:

```
  ✅ Created AGENTS.md
  ✅ Created CLAUDE.md
  ✅ Created .claude/skills/reflowfy/SKILL.md
  ✅ Created .mcp.json
  ✅ Created opencode.json
  📚 Docs: https://docs.example.com/mcp
```

:::note Upgrading from an earlier release
Earlier releases shipped the pages in the package, with `reflowfy docs` and `reflowfy mcp` to read
them. Both commands are gone. A project set up then has a `reflowfy-docs` entry that runs
`reflowfy mcp`: replace it with `reflowfy skill install --docs-url <address> --force` (which also
rewrites `AGENTS.md`/`CLAUDE.md`; keep a copy if you edited them).
:::

## In `reflowfy init`

`reflowfy init` installs the same context, controlled by `--agent` and `--docs-url`:

```bash
reflowfy init my_project --docs-url https://docs.example.com   # both tools
reflowfy init my_project --agent claude                        # address from $REFLOWFY_DOCS_URL
reflowfy init my_project --agent none                          # no agent files
```

## What the agent is told

The scaffolded `AGENTS.md` points the agent at the skill and the `reflowfy-docs` MCP tools, and
tells it to ask you to run `reflowfy skill install --docs-url` when those tools are missing. It
lists the commands to use (`reflowfy test <pipeline> --no-input --json -p key=value`,
`reflowfy new …`, `uv run pytest`, `uv add`) and sets a few rules: typed parameters, no
per-execution state on the pipeline instance, credentials through `secret("ENV")`, and a test
with `reflowfy.testing.run_pipeline` for every pipeline. The skill's workflow is: scaffold with
`reflowfy new`, write the hooks, check with `reflowfy test`, add an offline test, and run the
full stack only when asked. It names the page to read for each kind of task by id, which the
agent passes to `get_page`.
