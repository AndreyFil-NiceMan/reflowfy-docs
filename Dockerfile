# The Reflowfy docs in one image: the site, the agent bundle (pages as Markdown, search
# index, llms.txt) and the MCP server, served by one process on port 8080.
#
#   docker build -t reflowfy-docs .
#   docker run -p 8080:8080 -e SITE_URL=https://docs.example.com reflowfy-docs
#                                              # site at /, MCP at /mcp, health at /healthz
#
# SITE_URL is the address users reach it at (the OpenShift Route): it goes into the pages'
# links, the sitemap and llms.txt. Set it when running the image (needs a writable /tmp), or
# as a build arg to fix it in the image. Runs as any UID with GID 0 (OpenShift restricted SCC).
#
# Behind a proxy or without Docker Hub: override NODE_IMAGE / PYTHON_IMAGE / UV_IMAGE, and
# NPM_CONFIG_REGISTRY / UV_DEFAULT_INDEX for a package mirror.

ARG NODE_IMAGE=docker.io/library/node:20-bookworm-slim
ARG PYTHON_IMAGE=docker.io/library/python:3.12-slim
ARG UV_IMAGE=ghcr.io/astral-sh/uv:0.8
# Keep the default equal to PLACEHOLDER in agent/reflowfy_docs/address.py.
ARG SITE_URL=https://reflowfy-docs.invalid

FROM ${UV_IMAGE} AS uv

# --- 1. the Docusaurus site ----------------------------------------------------------------
FROM ${NODE_IMAGE} AS site
ARG SITE_URL
ARG NPM_CONFIG_REGISTRY
WORKDIR /src
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY docusaurus.config.ts sidebars.ts tsconfig.json ./
COPY src ./src
COPY static ./static
COPY docs ./docs
RUN SITE_URL="${SITE_URL%/}" BASE_URL=/ npm run build

# --- 2. the server's dependencies ----------------------------------------------------------
FROM ${PYTHON_IMAGE} AS deps
COPY --from=uv /uv /usr/local/bin/uv
ARG UV_DEFAULT_INDEX
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/app/venv
WORKDIR /opt/app/src
COPY agent/pyproject.toml agent/uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY agent/reflowfy_docs ./reflowfy_docs
RUN uv sync --locked --no-dev --no-editable

# --- 3. the agent bundle, written into the built site ----------------------------------------
FROM deps AS bundle
ARG SITE_URL
ARG DOCS_VERSION=latest
ARG DOCS_COMMIT
COPY --from=site /src/build /opt/app/site
COPY sidebars.ts /docs-repo/sidebars.ts
COPY docs /docs-repo/docs
RUN /opt/app/venv/bin/python -m reflowfy_docs.bundle --docs-root /docs-repo \
      --out /opt/app/site --site "${SITE_URL%/}" --version "$DOCS_VERSION" \
      --commit "${DOCS_COMMIT:-${OPENSHIFT_BUILD_COMMIT:-unknown}}"

# --- 4. runtime --------------------------------------------------------------------------
FROM ${PYTHON_IMAGE}
LABEL org.opencontainers.image.title="reflowfy-docs" \
      org.opencontainers.image.description="Reflowfy docs site, agent bundle and MCP server"
ENV PATH=/opt/app/venv/bin:$PATH PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    DOCS_SITE_ROOT=/opt/app/site PORT=8080
COPY --from=deps /opt/app/venv /opt/app/venv
COPY --from=bundle /opt/app/site /opt/app/site
RUN chgrp -R 0 /opt/app && chmod -R g=u /opt/app
USER 1001
EXPOSE 8080
CMD ["python", "-m", "reflowfy_docs.server"]
