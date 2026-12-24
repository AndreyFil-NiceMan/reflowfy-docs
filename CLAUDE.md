# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

This is the **documentation site for Reflowfy** — a horizontally scalable data movement and transformation framework (sources → transformations → destinations, scaled via Kafka + KEDA). This repo contains only the docs; the framework itself lives at `github.com/AndreyFil-NiceMan/reflowfy`. Almost all real content is Markdown under `docs/`.

## Commands

The project uses Docusaurus 3.10 (React 19). `package.json` declares `yarn`, but `npm`/`pnpm` work too. Node >= 20.

- `yarn start` — local dev server with hot reload (most edits reflect live)
- `yarn build` — generate static site into `build/` (also the best correctness check, see below)
- `yarn serve` — serve a built site locally
- `yarn typecheck` — `tsc` over the TS config/components (no emit)
- `yarn clear` — clear the `.docusaurus` cache (run this if dev server behaves stalely after structural changes)
- `yarn write-translations` — regenerate i18n translation JSON

The only test suite is the docs server's (`agent/`, below). **`yarn build` is the main gate** because `onBrokenLinks: 'throw'` (`docusaurus.config.ts`) makes the build fail on any broken internal link. Always run `yarn build` after adding/renaming/moving docs or changing links.

## Architecture & conventions

**Docs-only, served at root.** `routeBasePath: '/'` means docs are at the site root (no `/docs/` prefix). The blog is disabled. URLs map directly to the file path under `docs/` (e.g. `docs/cli/run.md` → `/cli/run`).

**Sidebar is manually curated, not auto-generated.** `sidebars.ts` lists every doc page explicitly under `mainSidebar`. When you add a new `.md` file under `docs/`, you must also add its doc ID to `sidebars.ts` or it won't appear in navigation. The navbar (`docusaurus.config.ts`) references this sidebar by id `mainSidebar`.

**`docs/superpowers/` is excluded** from the built site (`exclude: ['**/superpowers/**']`). It holds planning specs/plans, not published docs — don't link to it from real pages.

**Markdown front matter** drives ordering: `sidebar_position` sets order within a category. Pages use Docusaurus MDX features — Mermaid diagrams are enabled (` ```mermaid ` blocks), and Prism syntax highlighting is configured for `bash`, `yaml`, `python`.

**i18n.** The site is English-only (`docusaurus.config.ts` → `i18n.locales: ['en']`). A Hebrew (RTL) locale was experimented with and has been fully removed; no `i18n/` translation content or locale branching remains.

**Search** is `@easyops-cn/docusaurus-search-local`: `yarn build` writes `search-index.json` and
the reader's browser searches it, so it needs no hosted service (the image runs on air-gapped
clusters; never swap it for Algolia). It does not work under `yarn start`: use `yarn build &&
yarn serve`. New pages are indexed by themselves. The MCP server's `search_docs` is separate.

**Customization** beyond Markdown lives in `src/`: `src/pages/index.tsx` is the landing page, and `src/css/custom.css` holds the theme: the type, colours and state hues of the Reflowfy web console (`ui/DESIGN.md` in reflowfy), with fonts bundled from `@fontsource` for networks without internet access. The site follows the reader's light/dark setting. The home page's code sample and terminal output come from a real `reflowfy test` run; re-run it when you change them. No emoji icons, feature cards or slogans there.

## Content structure

Docs are grouped under `docs/` into: `getting-started/`, `core-concepts/` (incl. `pipelines/`), `sources/`, `destinations/`, `operations/` (running pipelines), `testing/`, `cli/`, and `deployment/`. Each describes a piece of the Reflowfy framework, so accuracy of code samples and CLI flags should track the upstream `reflowfy` repo.

## GitHub Pages

`.github/workflows/pages.yml` publishes the site and its static agent files (`llms.txt`,
`/agent/`) to GitHub Pages on every push to `main`: `https://<owner>.github.io/reflowfy-docs/`
(`BASE_URL=/reflowfy-docs/`), or the repository variable `PAGES_DOMAIN` once its DNS points at
Pages. Pages serves files only, so there is no `/mcp` there: agents use the OpenShift image below.
`DOCS_MCP_URL` (repository variable) makes `llms.txt` name that server; unset, it names none
(`bundle.py --mcp-url ""`). One-time setup: Settings → Pages → Source: GitHub Actions.

## The image: site + agent bundle + MCP server

The site is deployed as **one image to OpenShift** (`Dockerfile`, `deploy/openshift/` with its
README), not to a static host. `agent/` is a small Python project (uv, Python 3.11+):

- `reflowfy_docs/bundle.py` — after the site build, writes `build/agent/<version>/`
  (`manifest.json`, `pages/<id>.md`, `search.json`), `agent/latest/`,
  `llms.txt` and `llms-full.txt`. Standard library only. It reads `sidebars.ts`, so every page
  must be in the sidebar (or `EXCLUDED`) or the bundle fails. The first prose sentence is a
  page's description unless its front matter has `description:` (quote it if it has `: `).
- `reflowfy_docs/library.py` — loading a bundle, resolving page names, BM25 search.
- `reflowfy_docs/server.py` — one Starlette app: MCP at `/mcp` (`list_pages`, `get_page`,
  `search_docs`; MCP Python SDK 2.x, where FastMCP is `MCPServer`), `/healthz`, and the built
  site for every other path.

This MCP server is the **only** way coding agents read the docs: the reflowfy package holds no
copy of the pages (its `reflowfy docs` / `reflowfy mcp` / bundled pages were removed), and
`reflowfy skill install --docs-url <this server>` points a project's agents at `/mcp`. So the
checks reflowfy used to run on its own copy run here, against the installed reflowfy
(dependency group `reflowfy`, PyPI): `agent/tests/test_pages_against_reflowfy.py` parses every
Python block, checks each `from reflowfy import X`, runs the blocks starting
`# example: runs as-is`, resolves links between pages, and checks that the skill's routing table
names only bundled pages (`REFLOWFY_SKILL=<path to SKILL.md>` checks an unreleased one). Run
`uv run --group reflowfy pytest -q`; CI does.

```bash
SITE_URL=http://localhost:8080 npm run build
cd agent
uv run python -m reflowfy_docs.bundle --docs-root .. --out ../build --site http://localhost:8080
DOCS_SITE_ROOT=../build uv run python -m reflowfy_docs.server     # http://localhost:8080
uv run pytest -q
```

`SITE_URL`/`BASE_URL` (env) set the site's `url`/`baseUrl` at build time. The image is built for
no host (`https://reflowfy-docs.invalid`, `PLACEHOLDER` in `reflowfy_docs/address.py`) and the
server writes its `SITE_URL` env into a copy of the site when it starts, so one released image
fits every cluster; a `SITE_URL` build arg fixes the address in the image instead.

`.github/workflows/release.yml` (run by hand with a version, or on a published GitHub Release)
attaches the image to the Release as `reflowfy-docs-<version>.tar.gz`. The version is the
Reflowfy release the docs describe, plus `-1`, `-2`… for docs-only fixes.

CI (`.github/workflows/ci.yml`) builds the site, typechecks, bundles, runs `agent/tests`, and
builds and smoke-tests the image (`scripts/smoke_test_image.sh`).
