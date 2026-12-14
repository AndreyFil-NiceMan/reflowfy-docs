"""Build the agent bundle from the docs: the pages as Markdown, for agents and the MCP server.

Run after ``npm run build`` (it writes into the built site, so the same server serves both):

    python3 -m reflowfy_docs.bundle --docs-root .. --out ../build --version 1.1.14 \\
        --site https://docs.example.com

Writes, under ``<out>``:

- ``agent/<version>/manifest.json`` — source, commit, site, version, aliases and every page's
  id, title, section, URL, path and sha256;
- ``agent/<version>/pages/<id>.md`` — each page as an agent reads it: front matter gone (its
  ``title`` becomes the H1 when there is none), a ``> Online: <url>`` line under the H1, links
  to pages not bundled turned into URLs. Links between pages stay relative (the layout is
  the site's);
- ``agent/<version>/search.json`` — the pages cut at their ``##``/``###`` headings, for search;
- ``agent/<version>/bundle.tar.gz`` — ``manifest.json``, ``search.json`` + ``pages/``, byte-for-byte
  reproducible, for a CLI that keeps a copy (``reflowfy docs update``);
- ``agent/latest/`` — the same files, unless ``--version latest``; ``agent/versions.json``;
- ``llms.txt`` (an index, llmstxt.org) and ``llms-full.txt`` (every page) at the root.

Standard library only: the image build runs it before any dependency is installed.
"""

import argparse
import gzip
import hashlib
import io
import json
import posixpath
import re
import shutil
import subprocess
import sys
import tarfile
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

SOURCE = "github.com/AndreyFil-NiceMan/reflowfy-docs"
LATEST = "latest"

#: Pages of the site that are not about writing or running a pipeline.
EXCLUDED = {"roadmap"}

#: The topic names of the reflowfy skill's first release, kept so old names still resolve.
ALIASES: Dict[str, str] = {
    "pipeline": "core-concepts/pipelines/abstract-pipeline",
    "sources": "core-concepts/sources",
    "transformations": "core-concepts/transformations",
    "destinations": "core-concepts/destinations",
    "chaining": "operations/chaining",
    "reliability": "operations/retries",
    "testing": "testing/testing-pipelines",
    "operations": "operations/executions",
}

FRONT_MATTER = re.compile(r"\A---\n(.*?)\n---\n+", re.S)
#: A Markdown link whose target is a relative ``.md`` path, with an optional #anchor.
MD_LINK = re.compile(r"\]\((?!https?://|/|#)([^)\s#]+\.md)(#[^)\s]*)?\)")
SIDEBAR_ID = re.compile(r"'([a-z0-9][a-z0-9\-/]*)'")
CATEGORY = re.compile(r"label:\s*'([^']+)'")
LINK_ID = re.compile(r"id:\s*'([^']+)'")
HEADING = re.compile(r"^(#{2,3}) +(.+?)\s*$")
EXPLICIT_ID = re.compile(r"\s*\{#([^}]+)\}$")
FENCE = re.compile(r"^\s*(```|~~~)")


@dataclass
class Page:
    id: str
    title: str
    section: str
    url: str
    text: str
    description: str = ""


def _front_matter(text: str) -> Tuple[Dict[str, str], str]:
    match = FRONT_MATTER.match(text)
    if not match:
        return {}, text
    fields: Dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip().strip("'\"")
    return fields, text[match.end() :]


def page_url(site: str, doc_id: str, slug: Optional[str] = None) -> str:
    """A page's address: the site serves docs at its root, by path (or ``slug``)."""
    if slug:
        return site + (slug if slug.startswith("/") else "/" + slug)
    return f"{site}/{doc_id}"


def _rewrite_links(body: str, doc_id: str, bundled: set[str], site: str) -> str:
    folder = posixpath.dirname(doc_id)

    def replace(match: "re.Match[str]") -> str:
        target = posixpath.normpath(posixpath.join(folder, match.group(1)))[: -len(".md")]
        if target in bundled:
            return match.group(0)
        return f"]({page_url(site, target)}{match.group(2) or ''})"

    return MD_LINK.sub(replace, body)


def convert(doc_id: str, raw: str, bundled: set[str], site: str) -> Tuple[str, str]:
    """A site page as an agent reads it: (title, Markdown)."""
    fields, body = _front_matter(raw)
    body = _rewrite_links(body, doc_id, bundled, site)
    heading = re.match(r"# (.+)\n", body)
    if heading:
        title = heading.group(1).strip()
        rest = body[heading.end() :]
    else:
        title = fields.get("title") or doc_id.rsplit("/", 1)[-1].replace("-", " ").capitalize()
        rest = body
    url = page_url(site, doc_id, fields.get("slug"))
    text = f"# {title}\n\n> Online: {url}\n\n{rest.lstrip()}"
    return title, text.rstrip() + "\n"


def sidebar_order(sidebars: str) -> List[Tuple[str, str]]:
    """(doc id, top-level section label) in the order ``sidebars.ts`` lists them.

    A top-level doc entry (``'intro'``) has the section ``""``; a category's ``link`` doc
    counts as its first page.
    """
    order: List[Tuple[str, str]] = []
    section = ""
    depth = 0  # how many [ are open: 1 inside mainSidebar, 2+ inside a category's items
    for line in sidebars.splitlines():
        label = CATEGORY.search(line)
        if label and depth == 1:
            section = label.group(1)
        linked = LINK_ID.search(line)
        if linked:
            order.append((linked.group(1), section))
        elif depth >= 1 and "label:" not in line and "type:" not in line:
            # items: ['a', 'b'] on one line: the ids sit one [ deeper than the line starts.
            inner = depth + line.split("'", 1)[0].count("[")
            for doc_id in SIDEBAR_ID.findall(line):
                order.append((doc_id, section if inner > 1 else ""))
        depth += line.count("[") - line.count("]")
    return order


def _first_paragraph(text: str) -> str:
    """The page's first prose paragraph, to its first sentence: the llms.txt description."""
    blocks: List[List[str]] = [[]]
    in_fence = in_note = False
    for line in text.splitlines()[3:]:  # after the H1 and the Online line
        if FENCE.match(line):
            in_fence = not in_fence
            blocks.append([])
        elif not in_fence and line.strip().startswith(":::"):
            in_note = line.strip() != ":::"  # a :::note … ::: block is an aside
            blocks.append([])
        elif in_note:
            continue
        elif in_fence or not line.strip():
            blocks.append([])
        else:
            blocks[-1].append(line.strip())
    for block in blocks:
        if not block or block[0][0] in "#>|-*:<!" or re.match(r"\d+\. ", block[0]):
            continue
        prose = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", " ".join(block))
        if prose.endswith(":") and len(prose) < 80:
            continue  # "Or with uv:" leads into a list or a code block
        end = re.search(r"\.(\s|$)", prose)
        sentence = prose[: end.start() + 1] if end else prose
        return sentence if len(sentence) <= 240 else sentence[:239].rstrip() + "…"
    return ""


def collect(docs_root: Path, site: str) -> List[Page]:
    """Every bundled page of a docs checkout, in sidebar order."""
    docs = docs_root / "docs"
    order = sidebar_order((docs_root / "sidebars.ts").read_text(encoding="utf-8"))
    on_disk = {
        p.relative_to(docs).with_suffix("").as_posix()
        for p in docs.rglob("*.md")
        if "superpowers" not in p.parts
    }
    missing = [doc_id for doc_id, _ in order if doc_id not in on_disk]
    if missing:
        raise SystemExit(f"sidebars.ts names pages that do not exist: {', '.join(missing)}")
    unlisted = on_disk - {doc_id for doc_id, _ in order} - EXCLUDED
    if unlisted:
        raise SystemExit(f"pages not in sidebars.ts (add them or EXCLUDED): {sorted(unlisted)}")
    bundled = {doc_id for doc_id, _ in order} - EXCLUDED
    pages: List[Page] = []
    for doc_id, section in order:
        if doc_id in EXCLUDED:
            continue
        raw = (docs / f"{doc_id}.md").read_text(encoding="utf-8")
        title, text = convert(doc_id, raw, bundled, site)
        fields, _ = _front_matter(raw)
        url = page_url(site, doc_id, fields.get("slug"))
        description = fields.get("description") or _first_paragraph(text)
        pages.append(Page(doc_id, title, section, url, text, description))
    return pages


def slugify(heading: str) -> str:
    """The anchor Docusaurus gives a heading (github-slugger's rules)."""
    text = re.sub(r"`|\*\*|__|\[([^\]]*)\]\([^)]*\)", r"\1", heading).lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def sections(page: Page) -> List[Dict[str, str]]:
    """The page cut at its ``##``/``###`` headings (not inside code), for search."""
    chunks: List[Dict[str, str]] = []
    heading, anchor, lines = page.title, "", []
    in_fence = False

    def flush() -> None:
        body = "\n".join(lines).strip()
        if body or anchor:
            url = page.url + (f"#{anchor}" if anchor else "")
            chunks.append(
                {
                    "id": page.id,
                    "title": page.title,
                    "section": page.section,
                    "heading": heading,
                    "url": url,
                    "text": body,
                }
            )

    for line in page.text.splitlines()[3:]:  # after the H1 and the Online line
        if FENCE.match(line):
            in_fence = not in_fence
        match = None if in_fence else HEADING.match(line)
        if match:
            flush()
            raw = match.group(2)
            explicit = EXPLICIT_ID.search(raw)
            heading = EXPLICIT_ID.sub("", raw).strip()
            anchor = explicit.group(1) if explicit else slugify(heading)
            lines = []
        else:
            lines.append(line)
    flush()
    return chunks


def _commit(docs_root: Path) -> str:
    try:
        out = subprocess.run(
            ["git", "-C", str(docs_root), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return "unknown"
    return out.stdout.strip()


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def render(pages: List[Page], *, site: str, version: str, commit: str) -> Dict[str, bytes]:
    """The files of one version's bundle, keyed by path relative to ``agent/<version>/``."""
    manifest = {
        "source": SOURCE,
        "commit": commit,
        "site": site,
        "version": version,
        "aliases": ALIASES,
        "pages": [
            {
                "id": p.id,
                "title": p.title,
                "section": p.section,
                "url": p.url,
                "path": f"pages/{p.id}.md",
                "description": p.description,
                "sha256": sha256(p.text),
            }
            for p in pages
        ],
    }
    files: Dict[str, bytes] = {f"pages/{p.id}.md": p.text.encode("utf-8") for p in pages}
    files["manifest.json"] = _json(manifest)
    files["search.json"] = _json([chunk for p in pages for chunk in sections(p)])
    files["bundle.tar.gz"] = _tarball(files)
    return files


def _json(data: object) -> bytes:
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def _tarball(files: Dict[str, bytes]) -> bytes:
    """``files`` as a .tar.gz that is the same bytes for the same files (no times, no owner)."""
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w", format=tarfile.PAX_FORMAT) as tar:
        for name in sorted(files):
            info = tarfile.TarInfo(name)
            info.size = len(files[name])
            info.mode = 0o644
            info.mtime = 0
            tar.addfile(info, io.BytesIO(files[name]))
    out = io.BytesIO()
    with gzip.GzipFile(fileobj=out, mode="wb", mtime=0) as gz:
        gz.write(raw.getvalue())
    return out.getvalue()


def llms_txt(pages: List[Page], site: str, version: str) -> str:
    """The llmstxt.org index: one line per page, linking its Markdown."""
    lines = [
        "# Reflowfy",
        "",
        "> Horizontally scalable data movement and transformation framework: pipelines fetch",
        "> from sources, apply transformations and write to destinations, sharded into jobs.",
        "",
        f"Markdown of every page: {site}/agent/{version}/pages/<id>.md. "
        f"All pages in one file: {site}/llms-full.txt. MCP server: {site}/mcp.",
    ]
    current = None
    for p in pages:
        section = p.section or "Start here"
        if section != current:
            lines += ["", f"## {section}", ""]
            current = section
        note = f": {p.description}" if p.description else ""
        lines.append(f"- [{p.title}]({site}/agent/{version}/pages/{p.id}.md){note}")
    return "\n".join(lines) + "\n"


def llms_full_txt(pages: List[Page]) -> str:
    return "\n\n---\n\n".join(p.text.rstrip() for p in pages) + "\n"


def write(out: Path, files: Dict[str, bytes], version: str) -> None:
    folder = out / "agent" / version
    if folder.exists():
        shutil.rmtree(folder)
    for relative, data in files.items():
        path = folder / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--docs-root", type=Path, required=True, help="reflowfy-docs checkout")
    parser.add_argument("--out", type=Path, required=True, help="the built site (build/)")
    parser.add_argument("--site", required=True, help="the address the site is served at")
    parser.add_argument("--version", default=LATEST, help="the Reflowfy release, e.g. 1.1.14")
    parser.add_argument("--commit", default="", help="the docs commit (default: git rev-parse)")
    args = parser.parse_args(argv)

    site = args.site.rstrip("/")
    pages = collect(args.docs_root, site)
    commit = args.commit or _commit(args.docs_root)
    versions = [args.version] if args.version == LATEST else [args.version, LATEST]
    for version in versions:
        write(args.out, render(pages, site=site, version=version, commit=commit), version)
    (args.out / "agent" / "versions.json").write_bytes(
        _json({"latest": args.version, "versions": versions})
    )
    (args.out / "llms.txt").write_text(llms_txt(pages, site, LATEST), encoding="utf-8")
    (args.out / "llms-full.txt").write_text(llms_full_txt(pages), encoding="utf-8")
    print(f"bundled {len(pages)} pages as {', '.join(versions)} into {args.out / 'agent'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
