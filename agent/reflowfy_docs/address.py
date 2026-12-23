"""The address the site is served at, set when the server starts.

Docusaurus and the bundle write the site's address into the pages (canonical links, the
sitemap, ``llms.txt``, page URLs in the MCP answers). A released image is built once for every
host, with ``PLACEHOLDER`` as its address; ``at_address`` serves a copy with the real one.
"""

import json
import logging
import re
import shutil
from pathlib import Path

from reflowfy_docs.bundle import sha256

logger = logging.getLogger("reflowfy_docs")

#: The address of an image built without the SITE_URL build arg (the Dockerfile's default).
PLACEHOLDER = "https://reflowfy-docs.invalid"
#: The files the address is written into.
TEXT = {".html", ".js", ".json", ".md", ".txt", ".xml"}
#: Scheme, host and port only: the site is built for the root path.
ADDRESS = re.compile(r"https?://[A-Za-z0-9.-]+(:\d+)?")


def built_address(root: Path) -> str:
    """The address the site under ``root`` was built with."""
    manifest = json.loads((root / "agent" / "latest" / "manifest.json").read_text("utf-8"))
    site: str = manifest["site"]
    return site


def at_address(root: Path, address: str, work: Path, *, port: int = 8080) -> Path:
    """The site under ``root`` as served at ``address``: ``root`` itself when it was built with
    that address (or ``address`` is empty), else a rewritten copy in ``work``."""
    built = built_address(root)
    address = address.strip().rstrip("/")
    if not address:
        if built != PLACEHOLDER:
            return root
        address = f"http://localhost:{port}"
        logger.warning("SITE_URL is not set: links in the pages point at %s", address)
    if not ADDRESS.fullmatch(address):
        raise SystemExit(f"SITE_URL must be https://<host>, without a path; got {address!r}")
    if address == built:
        return root

    copy = work / "site"
    shutil.copytree(root, copy)
    old, new = built.encode(), address.encode()
    for path in copy.rglob("*"):
        if path.suffix in TEXT and path.is_file():
            data = path.read_bytes()
            if old in data:
                path.write_bytes(data.replace(old, new))
    for manifest_path in copy.glob("agent/*/manifest.json"):
        _rehash(manifest_path)
    logger.info("Serving the site at %s", address)
    return copy


def _rehash(manifest_path: Path) -> None:
    """The pages changed, so the manifest's checksums must too."""
    manifest = json.loads(manifest_path.read_text("utf-8"))
    for page in manifest["pages"]:
        page["sha256"] = sha256((manifest_path.parent / page["path"]).read_text("utf-8"))
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", "utf-8")
