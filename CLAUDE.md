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

There is no test suite. **`yarn build` is the de facto CI gate** because `onBrokenLinks: 'throw'` (`docusaurus.config.ts`) makes the build fail on any broken internal link. Always run `yarn build` after adding/renaming/moving docs or changing links.

## Architecture & conventions

**Docs-only, served at root.** `routeBasePath: '/'` means docs are at the site root (no `/docs/` prefix). The blog is disabled. URLs map directly to the file path under `docs/` (e.g. `docs/cli/run.md` → `/cli/run`).

**Sidebar is manually curated, not auto-generated.** `sidebars.ts` lists every doc page explicitly under `mainSidebar`. When you add a new `.md` file under `docs/`, you must also add its doc ID to `sidebars.ts` or it won't appear in navigation (e.g. `docs/cli/version.md` currently exists but is not yet wired into the sidebar). The navbar (`docusaurus.config.ts`) references this sidebar by id `mainSidebar`.

**`docs/superpowers/` is excluded** from the built site (`exclude: ['**/superpowers/**']`). It holds planning specs/plans, not published docs — don't link to it from real pages.

**Markdown front matter** drives ordering: `sidebar_position` sets order within a category. Pages use Docusaurus MDX features — Mermaid diagrams are enabled (` ```mermaid ` blocks), and Prism syntax highlighting is configured for `bash`, `yaml`, `python`.

**i18n.** The site is English-only (`docusaurus.config.ts` → `i18n.locales: ['en']`). A Hebrew (RTL) locale was experimented with and has been fully removed; no `i18n/` translation content or locale branching remains.

**Customization** beyond Markdown lives in `src/`: `src/pages/index.tsx` is the landing page, `src/components/HomepageFeatures/` the feature cards, and `src/css/custom.css` holds theme/color overrides (default color mode is `dark`).

## Content structure

Docs are grouped under `docs/` into: `getting-started/`, `core-concepts/` (incl. `pipelines/`), `sources/`, `destinations/`, `cli/`, and `deployment/`. Each describes a piece of the Reflowfy framework, so accuracy of code samples and CLI flags should track the upstream `reflowfy` repo.
