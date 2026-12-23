import json
from pathlib import Path

import pytest
from starlette.testclient import TestClient

from reflowfy_docs.address import PLACEHOLDER, at_address
from reflowfy_docs.bundle import sha256
from reflowfy_docs.server import create_app

SITE = "https://docs.example.com"  # what conftest builds the site with
HOST = "https://docs.corp.example"


@pytest.fixture
def released(site: Path) -> Path:
    """The site as a released image holds it: built for no particular host."""
    for path in site.rglob("*"):
        if path.is_file():
            path.write_text(path.read_text().replace(SITE, PLACEHOLDER))
    (site / "index.html").write_text(f'<link rel="canonical" href="{PLACEHOLDER}/">')
    return site


def test_every_file_gets_the_address_and_the_original_is_untouched(released: Path, tmp_path: Path) -> None:
    root = at_address(released, f"{HOST}/", tmp_path / "work")
    files = [p for p in root.rglob("*") if p.is_file()]
    assert len(files) == len([p for p in released.rglob("*") if p.is_file()])
    assert not [p for p in files if PLACEHOLDER in p.read_text()]
    assert PLACEHOLDER in (released / "index.html").read_text()

    with TestClient(create_app(root)) as client:
        assert f'href="{HOST}/"' in client.get("/").text
        assert f"MCP server: {HOST}/mcp" in client.get("/llms.txt").text


def test_the_manifest_checksums_match_the_rewritten_pages(released: Path, tmp_path: Path) -> None:
    root = at_address(released, HOST, tmp_path / "work")
    for version in ("1.2.3", "latest"):
        folder = root / "agent" / version
        for page in json.loads((folder / "manifest.json").read_text())["pages"]:
            assert page["sha256"] == sha256((folder / page["path"]).read_text())
            assert page["url"].startswith(HOST)


def test_without_an_address_a_released_image_links_to_localhost(released: Path, tmp_path: Path) -> None:
    root = at_address(released, "", tmp_path / "work", port=9000)
    assert "http://localhost:9000/mcp" in (root / "llms.txt").read_text()


@pytest.mark.parametrize("address", ["", SITE, f"{SITE}/"])
def test_an_image_built_for_its_host_is_served_as_it_is(site: Path, tmp_path: Path, address: str) -> None:
    assert at_address(site, address, tmp_path / "work") == site


@pytest.mark.parametrize("address", ["docs.corp.example", f"{HOST}/docs", 'https://x"><script>'])
def test_an_address_that_is_not_scheme_and_host_is_refused(released: Path, tmp_path: Path, address: str) -> None:
    with pytest.raises(SystemExit, match="SITE_URL must be"):
        at_address(released, address, tmp_path / "work")
