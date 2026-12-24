"""The real pages against the installed reflowfy (dependency group ``reflowfy``).

Agents read these pages over this server's MCP and nowhere else, so what the reflowfy package
used to check on its own copy is checked here: every Python block parses, every name imported
from ``reflowfy`` exists, the blocks marked runnable run, links between pages resolve, and the
skill reflowfy installs (its ``SKILL.md``) routes only to pages the bundle holds.

Run with ``uv run --group reflowfy pytest``; without reflowfy installed these tests skip.
Set ``REFLOWFY_SKILL`` to a ``SKILL.md`` to check one that is not released yet.
"""

import ast
import os
import posixpath
import re
import textwrap
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pytest

from reflowfy_docs import bundle

from .conftest import REPO

reflowfy = pytest.importorskip("reflowfy")

RUNNABLE = "# example: runs as-is"
PAGES = bundle.collect(REPO, "https://reflowfy.dev")
IDS = {p.id for p in PAGES}

# Names the pages describe that are on reflowfy's main but not yet in the release on PyPI
# (1.2.0 is the latest). Empty it when the next release is out.
NEXT_RELEASE = {"ibm_mq_destination"}


def _python_blocks() -> List[Tuple[str, int, str]]:
    """Every ```python block: (page id, number, code), dedented (a block in a list item)."""
    return [
        (page.id, number, textwrap.dedent(match.group(1)))
        for page in PAGES
        for number, match in enumerate(re.finditer(r"```python\n(.*?)```", page.text, re.S))
    ]


BLOCKS = _python_blocks()
RUNNABLE_BLOCKS = [b for b in BLOCKS if b[2].startswith(RUNNABLE)]
BLOCK_IDS = [f"{page}-{number}" for page, number, _ in BLOCKS]
RUNNABLE_IDS = [f"{page}-{number}" for page, number, _ in RUNNABLE_BLOCKS]


@pytest.mark.parametrize("page,number,code", BLOCKS, ids=BLOCK_IDS)
def test_every_python_block_parses(page: str, number: int, code: str) -> None:
    ast.parse(code)


@pytest.mark.parametrize("page,number,code", BLOCKS, ids=BLOCK_IDS)
def test_every_name_imported_from_reflowfy_exists(page: str, number: int, code: str) -> None:
    for node in ast.walk(ast.parse(code)):
        if isinstance(node, ast.ImportFrom) and node.module == "reflowfy":
            for alias in node.names:
                if alias.name in NEXT_RELEASE and not hasattr(reflowfy, alias.name):
                    continue
                assert hasattr(reflowfy, alias.name), f"{page}: reflowfy.{alias.name}"


@pytest.mark.parametrize("page,number,code", RUNNABLE_BLOCKS, ids=RUNNABLE_IDS)
def test_the_runnable_examples_run(page: str, number: int, code: str) -> None:
    namespace: Dict[str, Any] = {"__name__": f"docs_example_{page.replace('/', '_')}_{number}"}
    exec(compile(code, f"<{page}.md block {number}>", "exec"), namespace)


def test_there_are_runnable_examples_in_the_main_pages() -> None:
    sections = {b[0].split("/")[0] for b in RUNNABLE_BLOCKS}
    assert {"core-concepts", "testing"} <= sections
    assert len(RUNNABLE_BLOCKS) >= 5


def test_links_between_pages_resolve() -> None:
    for page in PAGES:
        folder = posixpath.dirname(page.id)
        for target in re.findall(r"\]\((?!https?://)([^)\s#]+)\.md", page.text):
            resolved = posixpath.normpath(posixpath.join(folder, target))
            assert resolved in IDS, f"{page.id} links to {target}.md"


def test_the_aliases_name_bundled_pages() -> None:
    assert set(bundle.ALIASES.values()) <= IDS


def test_the_skill_routes_only_to_bundled_pages() -> None:
    # REFLOWFY_SKILL checks a reflowfy checkout's unreleased skill (../reflowfy/reflowfy/agent/
    # content/SKILL.md); else the installed release's.
    skill = Path(
        os.environ.get("REFLOWFY_SKILL")
        or Path(reflowfy.__file__).parent / "agent" / "content" / "SKILL.md"
    )
    text = skill.read_text(encoding="utf-8")
    if "`references/" in text:
        pytest.skip(f"reflowfy {reflowfy.__version__}'s skill routes to its own references/")
    rows = [line for line in text.splitlines() if line.startswith("| ") and "---" not in line]
    cells = " ".join(row.rsplit("|", 2)[-2] for row in rows[1:])  # the "Read" column
    linked = set(re.findall(r"`([a-z0-9\-]+(?:/[a-z0-9\-]+)*)`", cells))
    # A group, `sources/<elasticsearch, sql, api, s3>`, names one page per item.
    for folder, items in re.findall(r"`([a-z0-9\-/]+)/<([^>]+)>`", cells):
        linked |= {f"{folder}/{item.strip()}" for item in items.split(",")}
    assert linked and linked <= IDS, sorted(linked - IDS)
