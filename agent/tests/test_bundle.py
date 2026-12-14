import json
from pathlib import Path
from typing import Optional

import pytest

from reflowfy_docs import bundle

from .conftest import REPO, SITE


def manifest(site: Path, version: str = "latest") -> dict:
    return json.loads((site / "agent" / version / "manifest.json").read_text())


def test_pages_come_in_sidebar_order_with_their_sections(site: Path) -> None:
    pages = manifest(site)["pages"]
    assert [(p["id"], p["section"]) for p in pages] == [
        ("intro", ""),
        ("operations/retries", "Running Pipelines"),
        ("operations/chaining", "Running Pipelines"),
        ("sources/overview", "Sources Reference"),
        ("sources/kafka", "Sources Reference"),
        ("destinations/kafka", "Destinations Reference"),
    ]


def test_a_page_has_no_front_matter_and_names_its_address(site: Path) -> None:
    text = (site / "agent/latest/pages/operations/chaining.md").read_text()
    assert text.startswith("# Chaining Pipelines\n\n> Online: https://docs.example.com/operations/chaining\n")
    assert "---" not in text.splitlines()[0:3]


def test_links_to_bundled_pages_stay_relative_others_become_addresses(site: Path) -> None:
    intro = (site / "agent/latest/pages/intro.md").read_text()
    assert "[retries](operations/retries.md)" in intro
    assert "[roadmap](https://docs.example.com/roadmap#next)" in intro
    assert not (site / "agent/latest/pages/roadmap.md").exists()


def test_manifest_hashes_and_descriptions(site: Path) -> None:
    data = manifest(site, "1.2.3")
    assert data["version"] == "1.2.3" and data["site"] == SITE
    assert data["aliases"]["reliability"] == "operations/retries"
    by_id = {p["id"]: p for p in data["pages"]}
    for page in data["pages"]:
        text = (site / "agent/1.2.3" / page["path"]).read_text()
        assert bundle.sha256(text) == page["sha256"]
    assert by_id["operations/retries"]["description"] == "Retry: at three levels."
    # The note is an aside, not the description.
    assert by_id["operations/chaining"]["description"] == "One pipeline can start another."


def test_latest_is_written_beside_the_version(site: Path) -> None:
    assert json.loads((site / "agent/versions.json").read_text()) == {
        "latest": "1.2.3",
        "versions": ["1.2.3", "latest"],
    }
    assert manifest(site)["version"] == "latest"


def test_search_sections_skip_code_and_keep_anchors(site: Path) -> None:
    chunks = json.loads((site / "agent/latest/search.json").read_text())
    retries = [c for c in chunks if c["id"] == "operations/retries"]
    assert [c["heading"] for c in retries] == ["Retries", "Step retries", "Job retries"]
    assert retries[1]["url"].endswith("/operations/retries#step-retries")
    assert retries[2]["url"].endswith("#job-retry")
    assert "## not a heading" in retries[1]["text"]


def test_llms_txt_lists_every_page_and_llms_full_holds_them(site: Path) -> None:
    index = (site / "llms.txt").read_text()
    assert index.startswith("# Reflowfy\n")
    assert "## Running Pipelines" in index
    assert f"- [Retries]({SITE}/agent/latest/pages/operations/retries.md): Retry: at three levels." in index
    full = (site / "llms-full.txt").read_text()
    assert full.count("> Online: ") == 6
    assert f"MCP server: {SITE}/mcp." in index


@pytest.mark.parametrize("mcp_url,line", [("", None), ("https://mcp.example.com/mcp", "https://mcp.example.com/mcp")])
def test_llms_txt_names_another_mcp_server_or_none(
    tmp_path: Path, docs_root: Path, mcp_url: str, line: Optional[str]
) -> None:
    # GitHub Pages serves files only: its llms.txt must not send agents to <site>/mcp.
    out = tmp_path / "pages"
    out.mkdir()
    bundle.main(["--docs-root", str(docs_root), "--out", str(out), "--site", SITE, "--mcp-url", mcp_url])
    index = (out / "llms.txt").read_text()
    assert f"{SITE}/mcp" not in index
    assert (f"MCP server: {line}." in index) if line else ("MCP server" not in index)


def test_a_page_missing_from_the_sidebar_fails(docs_root: Path) -> None:
    (docs_root / "docs" / "orphan.md").write_text("# Orphan\n")
    with pytest.raises(SystemExit, match="orphan"):
        bundle.collect(docs_root, SITE)


def test_a_sidebar_entry_with_no_page_fails(docs_root: Path) -> None:
    (docs_root / "docs" / "sources" / "kafka.md").unlink()
    with pytest.raises(SystemExit, match="sources/kafka"):
        bundle.collect(docs_root, SITE)


@pytest.mark.parametrize(
    ("heading", "anchor"),
    [
        ("Step retries", "step-retries"),
        ("Message headers: `headers`", "message-headers-headers"),
        ("`on_error=\"skip\"`", "on_errorskip"),
        ("Lease recovery: `JOB_MAX_ATTEMPTS`", "lease-recovery-job_max_attempts"),
    ],
)
def test_slugify_matches_docusaurus(heading: str, anchor: str) -> None:
    assert bundle.slugify(heading) == anchor


def test_the_real_docs_bundle(tmp_path: Path) -> None:
    """The repository's own pages: every sidebar entry exists and every page is bundled."""
    bundle.main(["--docs-root", str(REPO), "--out", str(tmp_path), "--site", SITE])
    pages = manifest(tmp_path)["pages"]
    assert len(pages) > 40
    assert all(p["description"] for p in pages), [p["id"] for p in pages if not p["description"]]
    aliases = manifest(tmp_path)["aliases"]
    assert set(aliases.values()) <= {p["id"] for p in pages}
