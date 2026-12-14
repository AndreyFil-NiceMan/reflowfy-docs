# Reflowfy docs over MCP

Date: 2026-12-14. Status: proposed.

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

### 1. The docs build produces a bundle (reflowfy-docs)

`yarn build` runs a post-build step (`scripts/build_agent_bundle.*`, moved here from reflowfy's
`sync_agent_docs.py`) that writes, next to the site:

```
build/agent/<version>/manifest.json     docs commit, reflowfy version range, pages: id,
                                         title, section, url, sha256
build/agent/<version>/pages/<id>.md      each page as Markdown: front matter stripped,
                                         "> Online: <url>" under the H1, links to pages
                                         not bundled turned into URLs
build/agent/<version>/search.json        a small full-text index (headings + paragraphs)
build/agent/<version>/bundle.tar.gz      all of the above, for offline use
build/llms.txt, build/llms-full.txt      for agents that only fetch URLs
```

`<version>` is `latest` for `main`, and a reflowfy version for each docs tag `v1.1.14`
(built from the tag, kept on later deploys). The manifest's `reflowfy` field states the
framework versions the pages describe.

### 2. The MCP server as a container (reflowfy-docs)

Decided 2026-12-14: the site is on **GitHub Pages** (static only, no account beyond GitHub), so
the MCP server is **a container image you run yourselves** (e.g. next to the Reflowfy services,
or on any host agents can reach), published to GHCR by the docs repo's CI. It is stateless,
speaks streamable HTTP on `/mcp`, and reads only the bundle files above, baked into the image
at build time (`latest` plus the release versions); no database, no secrets. `MCP_URL` in the
examples below is wherever you run it.

| Tool | Input | Output |
|---|---|---|
| `list_pages` | `section?`, `version?` | ids, titles, sections |
| `get_page` | `id` (id, unique last part, or an old topic alias), `version?` | the page's Markdown and URL |
| `search_docs` | `query`, `version?`, `limit?` (5) | matching pages with the passage and its heading |

Pages are also resources: `reflowfy://docs/<version>/<id>`. Unknown ids answer with the
closest ids, as `reflowfy docs` does. Read-only, no auth, rate-limited at the edge.

### 3. A local MCP server with the same tools (reflowfy)

`reflowfy mcp` runs a stdio MCP server inside the CLI, serving the same three tools from a
bundle on disk, found in this order:

1. `REFLOWFY_DOCS` (a folder or a `bundle.tar.gz`), e.g. baked into the image;
2. the cache `~/.cache/reflowfy/docs/<version>/`, filled by `reflowfy docs update`;
3. a fallback bundle in the wheel, refreshed only at framework releases.

`reflowfy docs [page]` reads the same way, so the CLI and the local server never differ.
`Dockerfile.base` downloads `bundle.tar.gz` for the release at build time into
`/opt/reflowfy/docs` and sets `REFLOWFY_DOCS`.

### 4. What `reflowfy init` / `skill install` write (reflowfy)

- `SKILL.md` only (workflow and rules, still hand-written in reflowfy), telling the agent to
  read pages through the `reflowfy-docs` MCP tools. No `docs/` folder in the project.
- The MCP config, by `--docs remote|local`. Since there is no public server, `remote` needs
  the address (`--mcp-url` or `REFLOWFY_DOCS_MCP_URL`); without one the default is `local`:
  - Claude Code `.mcp.json`: `{"reflowfy-docs": {"type": "http", "url": "$MCP_URL/mcp?version=<installed>"}}`,
    or `{"command": "reflowfy", "args": ["mcp"]}` for `local`;
  - OpenCode `opencode.json`: the matching remote or local entry.
  An existing entry is kept unless `--force` (as `AGENTS.md` is). Not named `memory`: Claude
  Code reserves that server name.
- `AGENTS.md` names the tools and, for tools without MCP, `reflowfy docs`.

### 5. Testing

- reflowfy-docs CI: build, bundle, then run every `# example: runs as-is` block against the
  reflowfy version the manifest names (the test moves out of reflowfy's unit suite), and
  call each MCP tool against the built bundle.
- reflowfy: `reflowfy mcp` and `reflowfy docs` against a fixture bundle; init/install write
  the config; the wheel's fallback bundle matches its manifest.

## Rollout

1. Deploy the docs site to GitHub Pages (`.github/workflows/deploy-pages.yml`; the URL is the
   github.io project URL until the repository variable `PAGES_DOMAIN` names a custom domain).
2. Bundle in the docs build; publish `llms.txt`.
3. MCP server container, built and pushed to GHCR by the docs CI.
4. reflowfy: `reflowfy mcp`, the bundle resolution order, `docs update`, init/install writing
   the MCP config, `SKILL.md` only. PR #148 is reworked: its wheel copy becomes the fallback
   bundle and `sync_agent_docs.py` moves to the docs repo.
5. Image: bundle in `Dockerfile.base`.

## Open decisions

- **Search.** A prebuilt JSON index scored in the function (simple, enough for ~50 pages)
  versus a hosted search service (not needed at this size).
- **Versions kept online.** Every release, or only the last N.
