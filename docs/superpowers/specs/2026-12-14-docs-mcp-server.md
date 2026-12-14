# Reflowfy docs over MCP

Date: 2026-12-14. Status: steps 1–4 built (reflowfy-docs `agent/`, `Dockerfile`,
`deploy/openshift/`; reflowfy `reflowfy/agent/library.py`, `mcp_server.py`, `reflowfy mcp`);
step 5 proposed.

## Problem

Coding agents working on a Reflowfy project need the framework's documentation. Today
(reflowfy PR #148) the docs site's pages are copied into the reflowfy wheel by
`scripts/sync_agent_docs.py` and written into each project by `reflowfy skill install`. That
ties every docs fix to a framework release, ships 45 pages into every project, and leaves two
repos to keep in step.

## Goal

Agents read the docs from the docs site, through MCP, the moment a docs change merges, with
no framework release. Air-gapped users keep working offline with the same tools.

## Design

### 1. The bundle (reflowfy-docs `agent/reflowfy_docs/bundle.py`)

Run after the site build, it writes into the built site (moved here from reflowfy's
`sync_agent_docs.py`; standard library only):

```
build/agent/<version>/manifest.json     source, commit, site, version, aliases, pages: id,
                                         title, section, url, path, description, sha256
build/agent/<version>/pages/<id>.md      each page as Markdown: front matter stripped,
                                         "> Online: <url>" under the H1, links to pages
                                         not bundled turned into URLs
build/agent/<version>/search.json        the pages cut at ##/### headings, with anchors
build/agent/<version>/bundle.tar.gz      manifest + pages, byte-for-byte reproducible
build/agent/latest/…, versions.json      latest = the version built
build/llms.txt, build/llms-full.txt      for agents that only fetch URLs
```

A page's `description` is its front matter `description`, else its first prose sentence.

### 2. One image on OpenShift (reflowfy-docs `Dockerfile`, `deploy/openshift/`)

Decided 2026-12-14: no public hosting. **One image** holds the site, the bundle and the MCP
server, and one process (`agent/reflowfy_docs/server.py`, Starlette + the MCP Python SDK 2.x)
serves them on 8080: the site at `/`, MCP (streamable HTTP, stateless, JSON answers) at
`/mcp`, `/healthz`. It runs as any UID with GID 0 and a read-only root. The cluster builds it
from the repository (BuildConfig, Docker strategy, `SITE_URL` = the Route's host as a build
arg) into an ImageStream that the Deployment follows; two replicas behind a TLS edge Route.
No database, no secrets. GitHub Actions only checks: site build, typecheck, bundle, server
tests, image build and a smoke test as a random UID. `MCP_URL` below is the Route.

The image serves the version it was built with (`DOCS_VERSION`) and `latest`; older releases
are not kept (a later step could add bundles of past tags at build time).

| Tool | Input | Output |
|---|---|---|
| `list_pages` | `section?` (part of the name), `version?` | version, versions, pages: id, title, section, url, description |
| `get_page` | `id` (id, unique last part, or an old topic alias), `version?` | the page's Markdown |
| `search_docs` | `query`, `version?`, `limit?` (5, max 20) | sections: id, heading, url, excerpt, score |

Search is BM25 over the sections in memory (light stemming, stopwords; page id, title and
heading weighed above the text): ~400 sections, no search service. Unknown ids answer with
the closest ones; an ambiguous last part names the pages. MCP resources were left out: the
tools cover it and page ids contain `/`. `MCP_ALLOWED_HOSTS` turns on the SDK's Host check.

### 3. A local MCP server with the same tools (reflowfy)

`reflowfy mcp` runs a stdio MCP server inside the CLI, serving the same three tools from a
bundle on disk, found in this order:

1. `REFLOWFY_DOCS` (a folder or a `bundle.tar.gz`), e.g. baked into the image;
2. the cache `$XDG_CACHE_HOME/reflowfy/docs` (default `~/.cache/reflowfy/docs`), filled by
   `reflowfy docs update [--from URL]` (`--reset` clears it); one bundle, with a `source.txt`
   naming the server it came from;
3. a fallback bundle in the wheel, refreshed only at framework releases.

`reflowfy docs [page]` reads the same way, so the CLI and the local server never differ.
The server is written by hand (newline-delimited JSON-RPC 2.0: `initialize`, `ping`,
`tools/list`, `tools/call`), so the wheel gains no `mcp` dependency. Step 5:
`Dockerfile.base` downloads `bundle.tar.gz` for the release at build time into
`/opt/reflowfy/docs` and sets `REFLOWFY_DOCS`.

### 4. What `reflowfy init` / `skill install` write (reflowfy)

- `SKILL.md` only (workflow and rules, still hand-written in reflowfy), telling the agent to
  read pages through the `reflowfy-docs` MCP tools. No `docs/` folder in the project.
- The MCP config, by `--docs remote|local`. Since there is no public server, `remote` needs
  the address (`--docs-url` or `REFLOWFY_DOCS_URL`); without one the default is `local`:
  - Claude Code `.mcp.json`: `{"reflowfy-docs": {"type": "http", "url": "$URL/mcp"}}`,
    or `{"type": "stdio", "command": "uv", "args": ["run", "--quiet", "reflowfy", "mcp"]}`
    for `local` (`reflowfy mcp` outside a uv project);
  - OpenCode `opencode.json`: the matching remote or local entry.
  An existing entry is kept unless `--force` (as `AGENTS.md` is). Not named `memory`: Claude
  Code reserves that server name.
- `AGENTS.md` names the tools and, for tools without MCP, `reflowfy docs`.

### 5. Testing

- reflowfy-docs CI (done): build, bundle, `agent/tests` (bundle, library, each MCP tool over
  HTTP, static serving), image build and smoke test. Still to move here: running every
  `# example: runs as-is` block against the reflowfy version the pages describe (today in
  reflowfy's unit suite).
- reflowfy: `reflowfy mcp` and `reflowfy docs` against a fixture bundle; init/install write
  the config; the wheel's fallback bundle matches its manifest.

## Rollout

1. ~~Site deploy~~: one image on OpenShift (`deploy/openshift/`). Done.
2. ~~Bundle and `llms.txt`~~. Done.
3. ~~MCP server~~, in the same image. Done.
4. ~~reflowfy~~: `reflowfy mcp`, the bundle resolution order, `docs update`, init/install
   writing the MCP config, `SKILL.md` only. PR #148 reworked: its wheel copy is the fallback
   bundle, and `sync_agent_docs.py` only runs this repo's `bundle.py` and unpacks the result.
   Built.
5. Image: bundle in `Dockerfile.base`.

## Open decisions

- **Versions kept online.** Today the image serves the version it was built with. Keeping
  past releases means fetching their bundles (from earlier images or tags) at build time.
- ~~Where reflowfy finds the server~~: `REFLOWFY_DOCS_URL` / `--docs-url` (the base address;
  `/mcp` is appended), since the address is each installation's Route.
