"""The docs site, its agent bundle and the MCP server, in one process.

    DOCS_SITE_ROOT=../build python -m reflowfy_docs.server     # http://0.0.0.0:8080

- ``/mcp`` — MCP over streamable HTTP (stateless, JSON answers): ``list_pages``, ``get_page``,
  ``search_docs``;
- ``/healthz`` — liveness and readiness;
- everything else — the built Docusaurus site, including ``/agent/...`` and ``/llms.txt``.

Settings (environment): ``DOCS_SITE_ROOT`` (default ``/opt/app/site``), ``PORT`` (8080),
``SITE_URL`` (the address users reach the site at, when it was not built for it; see
``address.py``: it needs a writable temporary directory),
``MCP_ALLOWED_HOSTS`` (comma-separated ``Host`` values; set it to turn on the MCP SDK's
DNS-rebinding check — the server holds only public docs, so it is off by default).
"""

import logging
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import FileResponse, PlainTextResponse, Response
from starlette.routing import Route

from reflowfy_docs.address import at_address
from reflowfy_docs.library import Library, UnknownPage, UnknownVersion

logger = logging.getLogger("reflowfy_docs")

INSTRUCTIONS = """\
The Reflowfy documentation: how to write, test, run and deploy Reflowfy pipelines.
Use search_docs for a question, get_page to read a page in full (pages link to each other by
relative .md paths: pass the target's id), and list_pages to see every page by section.
Pass `version` (e.g. "1.1.14") to read the docs of the release a project uses; the default is
the latest. A version this server does not serve answers from the latest docs, with a note
saying so."""

#: Long-lived caching for Docusaurus's hashed assets; everything else revalidates.
IMMUTABLE_PREFIX = "assets/"


def build_mcp(library: Library) -> MCPServer:
    mcp = MCPServer("reflowfy-docs", instructions=INSTRUCTIONS)

    def bundle(version: Optional[str]) -> Tuple[Any, Optional[str]]:
        """The bundle for ``version`` and, when it is not served, the note that the latest
        answered instead. Agents pass their project's release; failing them would cost a
        call for nothing, and the latest docs are the best this server has."""
        try:
            return library.bundle(version), None
        except UnknownVersion:
            latest = library.bundle()
            note = (
                f"Version {version!r} is not served here; this is from the {library.latest!r} "
                f"docs (served: {', '.join(library.versions)})."
            )
            logger.info("version_not_served", extra={"version": version})
            return latest, note

    @mcp.tool()
    def list_pages(section: Optional[str] = None, version: Optional[str] = None) -> Dict[str, Any]:
        """Every page of the Reflowfy docs, in reading order: id, title, section, URL and a
        one-line description. `section` keeps the sidebar sections whose name contains it
        (e.g. "sources")."""
        b, note = bundle(version)
        pages = [
            p.summary()
            for p in b.pages
            if section is None or section.strip().lower() in p.section.lower()
        ]
        if section is not None and not pages:
            sections = sorted({p.section for p in b.pages if p.section})
            raise ToolError(f"no section '{section}'; sections: {', '.join(sections)}")
        listing: Dict[str, Any] = {"version": b.version, "versions": library.versions}
        if note:
            listing["note"] = note
        return {**listing, "pages": pages}

    @mcp.tool()
    def get_page(id: str, version: Optional[str] = None) -> str:
        """One page as Markdown. `id` is a page id ("operations/retries"), its last part when
        unique ("retries"), or a topic name ("pipeline", "chaining", "testing")."""
        b, note = bundle(version)
        try:
            page = b.resolve(id)
        except UnknownPage as exc:
            raise ToolError(str(exc)) from exc
        return f"> {note}\n\n{b.text(page)}" if note else b.text(page)

    @mcp.tool()
    def search_docs(query: str, version: Optional[str] = None, limit: int = 5) -> List[Dict[str, Any]]:
        """Search the docs. Returns the best-matching sections (page id, heading, URL and a
        passage); read a whole page with get_page. `limit` is 1-20."""
        if not query.strip():
            raise ToolError("query is empty")
        b, note = bundle(version)
        hits: List[Dict[str, Any]] = b.search(query, limit)
        return [{**hit, "note": note} for hit in hits] if note else hits

    return mcp


def transport_security() -> TransportSecuritySettings:
    hosts = [h.strip() for h in os.environ.get("MCP_ALLOWED_HOSTS", "").split(",") if h.strip()]
    if not hosts:
        return TransportSecuritySettings(enable_dns_rebinding_protection=False)
    return TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=hosts,
        allowed_origins=[f"{scheme}://{h}" for h in hosts for scheme in ("https", "http")],
    )


def static_file(root: Path, path: str) -> Optional[Path]:
    """The built file for a URL path, as Docusaurus lays them out, never outside ``root``."""
    clean = path.strip("/")
    candidates = [clean, f"{clean}.html", f"{clean}/index.html"] if clean else ["index.html"]
    for candidate in candidates:
        target = (root / candidate).resolve()
        if target.is_file() and target.is_relative_to(root):
            return target
    return None


def site_routes(root: Path) -> List[Route]:
    root = root.resolve()
    not_found = root / "404.html"

    async def healthz(_: Request) -> Response:
        return PlainTextResponse("ok")

    async def serve(request: Request) -> Response:
        path = request.path_params.get("path", "")
        target = static_file(root, path)
        if target is None:
            if not_found.is_file():
                return FileResponse(not_found, status_code=404)
            return PlainTextResponse("Not Found", status_code=404)
        cache = (
            "public, max-age=31536000, immutable"
            if path.startswith(IMMUTABLE_PREFIX)
            else "public, max-age=300"
        )
        media = "text/markdown; charset=utf-8" if target.suffix == ".md" else None
        return FileResponse(target, media_type=media, headers={"Cache-Control": cache})

    return [
        Route("/healthz", healthz, methods=["GET"]),
        Route("/", serve, methods=["GET", "HEAD"]),
        Route("/{path:path}", serve, methods=["GET", "HEAD"]),
    ]


def create_app(site_root: Path) -> Starlette:
    library = Library(site_root)
    mcp = build_mcp(library)
    app = mcp.streamable_http_app(
        stateless_http=True,
        json_response=True,
        transport_security=transport_security(),
        host="0.0.0.0",
    )
    app.router.routes.extend(site_routes(site_root))  # after /mcp, so it keeps its route
    logger.info(
        "docs_server_ready",
        extra={"versions": library.versions, "pages": len(library.bundle().pages)},
    )
    return app


def main() -> None:
    import uvicorn

    logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"))
    root = Path(os.environ.get("DOCS_SITE_ROOT", "/opt/app/site"))
    port = int(os.environ.get("PORT", "8080"))
    with tempfile.TemporaryDirectory(prefix="reflowfy-docs-") as work:
        root = at_address(root, os.environ.get("SITE_URL", ""), Path(work), port=port)
        uvicorn.run(
            create_app(root),
            host="0.0.0.0",
            port=port,
            proxy_headers=True,
            forwarded_allow_ips="*",
            access_log=os.environ.get("ACCESS_LOG", "false").lower() == "true",
        )


if __name__ == "__main__":
    main()
