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

## Deploy a prebuilt image (air-gapped, or your own registry)

Each [release](https://github.com/AndreyFil-NiceMan/reflowfy-docs/releases) of this repository
has the image attached as `reflowfy-docs-<version>.tar.gz`. Load it and push it to your
registry:

```bash
docker load -i reflowfy-docs-1.1.18.tar.gz
docker tag reflowfy-docs:1.1.18 <registry>/reflowfy-docs:1.1.18
docker push <registry>/reflowfy-docs:1.1.18
```

The image fits any host: the server writes `SITE_URL` into the pages when it starts (a changed
host needs a restart, not a new build). To try it locally:
`docker run -p 8080:8080 reflowfy-docs:1.1.18`.

Set the four values marked `CHANGE` in `../openshift-prebuilt/kustomization.yaml` (image, tag,
`SITE_URL`, host), then:

```bash
oc new-project reflowfy-docs
oc apply -k deploy/openshift-prebuilt
oc rollout status deploy/reflowfy-docs
```

A registry that needs a login also needs a pull secret in the project:

```bash
oc create secret docker-registry registry-pull --docker-server=<registry> \
  --docker-username=<user> --docker-password=<token>
oc secrets link default registry-pull --for=pull
```

## Release an image

Actions → Release → Run workflow, with the Reflowfy release the docs describe (`1.1.18`). It
builds the image from the chosen branch, checks that it runs, creates the tag and the GitHub
Release, and attaches the image. For docs changed again for the same Reflowfy release, add a
number: `1.1.18-1`. Running it for an existing tag rebuilds that tag's commit.

## Versions

`DOCS_VERSION` (a build arg) names the Reflowfy release the docs describe, e.g. `1.1.14`; the
image serves it under that name and as `latest`. An agent asks for it with the tools'
`version` argument; a version the image does not serve is answered from `latest`, with a note
saying so (log `version_not_served`). Set `DOCS_VERSION` so the release your projects use is
served by name.

## Connect an agent

In a Reflowfy project, one command writes the skill and both configs below:

```bash
reflowfy skill install --docs-url https://<host>
```

By hand:

Claude Code (`.mcp.json` in the project):

```json
{"mcpServers": {"reflowfy-docs": {"type": "http", "url": "https://<host>/mcp"}}}
```

OpenCode (`opencode.json`):

```json
{"mcp": {"reflowfy-docs": {"type": "remote", "url": "https://<host>/mcp"}}}
```

Check the server itself:

```bash
curl -s https://<host>/healthz
curl -s -X POST https://<host>/mcp \
  -H 'Accept: application/json, text/event-stream' -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
```

The agent's machine must trust the Route's certificate. With an internal CA, start Claude Code
with `NODE_EXTRA_CA_CERTS=<ca.pem>`.

## Settings

| Variable | Default | |
|---|---|---|
| `PORT` | `8080` | |
| `SITE_URL` | the build's | the address users open, `https://<host>`; needs a writable `/tmp` |
| `MCP_ALLOWED_HOSTS` | unset | the Route host(s), comma-separated, to make `/mcp` refuse other `Host` headers |
| `LOG_LEVEL` | `INFO` | |
| `ACCESS_LOG` | `false` | `true` logs every request |

The server keeps no state and needs no secrets; scale `replicas` freely.
