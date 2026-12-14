# The Reflowfy docs on OpenShift

One image holds everything: the docs site, the agent bundle (every page as Markdown, a search
index, `llms.txt`) and an MCP server for coding agents. One process serves it on port 8080:

| Path | What |
|---|---|
| `/` | the docs site |
| `/mcp` | MCP server (streamable HTTP): `list_pages`, `get_page`, `search_docs` |
| `/llms.txt`, `/llms-full.txt` | the page index / every page in one file |
| `/agent/<version>/…` | `manifest.json`, `pages/<id>.md`, `search.json` |
| `/healthz` | probes |

## Deploy

1. Set your host in two places: `SITE_URL` in `buildconfig.yaml` and `host` in `route.yaml`
   (the pages' links and `llms.txt` are built with it).
2. If the repository is private, create the source secret named in `buildconfig.yaml`.
3. Apply and build:

   ```bash
   oc new-project reflowfy-docs        # or any project
   oc apply -k deploy/openshift
   oc start-build reflowfy-docs --follow
   oc rollout status deploy/reflowfy-docs
   ```

Each build pushes `reflowfy-docs:latest` to the ImageStream and the Deployment rolls it out.
Rebuild after the docs change: `oc start-build reflowfy-docs`, or add a GitHub webhook trigger
to the BuildConfig (`oc set triggers bc/reflowfy-docs --from-github`).

The build needs Docker Hub, ghcr.io, npm and PyPI, or mirrors of them: the commented build
args in `buildconfig.yaml` point it at yours.

**Building elsewhere instead.** `docker build --build-arg SITE_URL=https://<host> -t <registry>/reflowfy-docs .`,
push it, then drop `imagestream.yaml` and `buildconfig.yaml` from `kustomization.yaml` and the
trigger annotation from `deployment.yaml`, and set the Deployment's image to yours.

## Versions

`DOCS_VERSION` (a build arg) names the Reflowfy release the docs describe, e.g. `1.1.14`; the
image serves it under that name and as `latest`. An agent asks for it with the tools'
`version` argument; a version the image does not serve is answered from `latest`, with a note
saying so (log `version_not_served`). Set `DOCS_VERSION` so the release your projects use is
served by name.

## Connect an agent

Claude Code (`.mcp.json` in the project):

```json
{"mcpServers": {"reflowfy-docs": {"type": "http", "url": "https://<host>/mcp"}}}
```

OpenCode (`opencode.json`):

```json
{"mcp": {"reflowfy-docs": {"type": "remote", "url": "https://<host>/mcp"}}}
```

Check it with `curl -s https://<host>/llms.txt`.

## Settings

| Variable | Default | |
|---|---|---|
| `PORT` | `8080` | |
| `MCP_ALLOWED_HOSTS` | unset | the Route host(s), comma-separated, to make `/mcp` refuse other `Host` headers |
| `LOG_LEVEL` | `INFO` | |
| `ACCESS_LOG` | `false` | `true` logs every request |

The server keeps no state and needs no secrets; scale `replicas` freely.
