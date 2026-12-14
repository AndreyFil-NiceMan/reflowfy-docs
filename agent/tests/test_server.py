import json
from pathlib import Path
from typing import Any, Dict, Iterator

import pytest
from starlette.testclient import TestClient

from reflowfy_docs.library import Library, UnknownPage, UnknownVersion, stem
from reflowfy_docs.server import create_app, static_file

HEADERS = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}


@pytest.fixture
def client(site: Path) -> Iterator[TestClient]:
    with TestClient(create_app(site)) as c:
        yield c


def rpc(client: TestClient, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
    response = client.post(
        "/mcp", headers=HEADERS, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    )
    assert response.status_code == 200, response.text
    body: Dict[str, Any] = response.json()
    return body


def call(client: TestClient, tool: str, **arguments: Any) -> Dict[str, Any]:
    result: Dict[str, Any] = rpc(client, "tools/call", {"name": tool, "arguments": arguments})["result"]
    return result


# --- the library ---------------------------------------------------------------------------


def test_pages_resolve_by_id_last_part_and_alias(site: Path) -> None:
    b = Library(site).bundle()
    assert b.resolve("operations/retries").id == "operations/retries"
    assert b.resolve("retries").id == "operations/retries"
    assert b.resolve("reliability").id == "operations/retries"
    assert b.resolve("/operations/chaining.md").id == "operations/chaining"


def test_an_ambiguous_last_part_names_the_pages(site: Path) -> None:
    with pytest.raises(UnknownPage, match="ambiguous: sources/kafka, destinations/kafka"):
        Library(site).bundle().resolve("kafka")


def test_an_unknown_page_suggests_the_closest(site: Path) -> None:
    with pytest.raises(UnknownPage, match="Did you mean: retries"):
        Library(site).bundle().resolve("retry")


def test_an_unknown_version_lists_the_served_ones(site: Path) -> None:
    with pytest.raises(UnknownVersion, match="available: 1.2.3, latest"):
        Library(site).bundle("9.9")
    assert Library(site).bundle("1.2.3").version == "1.2.3"


def test_search_ranks_the_section_and_stems_words(site: Path) -> None:
    results = Library(site).bundle().search("how do I retry a failed job", limit=3)
    assert results[0]["id"] == "operations/retries"
    assert results[0]["heading"] == "Job retries"
    assert "job_retry" in results[0]["excerpt"]
    assert Library(site).bundle().search("the of a") == []


@pytest.mark.parametrize(
    ("word", "stemmed"),
    [("retries", "retry"), ("retrying", "retry"), ("headers", "header"), ("class", "class"), ("job_retry", "job_retry")],
)
def test_stem(word: str, stemmed: str) -> None:
    assert stem(word) == stemmed


# --- the MCP tools ---------------------------------------------------------------------------


def test_the_server_offers_three_tools(client: TestClient) -> None:
    init = rpc(
        client,
        "initialize",
        {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}},
    )["result"]
    assert init["serverInfo"]["name"] == "reflowfy-docs"
    assert "search_docs" in init["instructions"]
    tools = rpc(client, "tools/list", {})["result"]["tools"]
    assert {t["name"] for t in tools} == {"list_pages", "get_page", "search_docs"}


def test_list_pages_by_section(client: TestClient) -> None:
    result = call(client, "list_pages", section="sources")
    pages = result["structuredContent"]["result"]["pages"]
    assert [p["id"] for p in pages] == ["sources/overview", "sources/kafka"]
    assert result["structuredContent"]["result"]["versions"] == ["1.2.3", "latest"]


def test_list_pages_unknown_section(client: TestClient) -> None:
    result = call(client, "list_pages", section="nope")
    assert result["isError"] and "Running Pipelines" in result["content"][0]["text"]


def test_get_page_returns_markdown(client: TestClient) -> None:
    result = call(client, "get_page", id="chaining", version="1.2.3")
    assert result["content"][0]["text"].startswith("# Chaining Pipelines\n")


def test_get_page_errors_are_tool_errors(client: TestClient) -> None:
    assert call(client, "get_page", id="kafka")["isError"]


def test_a_version_not_served_answers_from_the_latest_with_a_note(client: TestClient) -> None:
    # Agents pass their project's release; one this server lacks must not cost a failed call.
    page = call(client, "get_page", id="chaining", version="0.1")
    assert not page["isError"]
    text = page["content"][0]["text"]
    assert text.startswith("> Version '0.1' is not served here; this is from the '1.2.3' docs")
    assert "# Chaining Pipelines\n" in text
    listing = call(client, "list_pages", version="0.1")["structuredContent"]["result"]
    assert listing["version"] in ("1.2.3", "latest") and "'0.1' is not served" in listing["note"]
    hits = call(client, "search_docs", query="kafka headers", version="0.1", limit=1)
    assert "'0.1' is not served" in hits["structuredContent"]["result"][0]["note"]
    plain = call(client, "search_docs", query="kafka headers", limit=1)
    assert "note" not in plain["structuredContent"]["result"][0]


def test_search_docs(client: TestClient) -> None:
    result = call(client, "search_docs", query="kafka headers", limit=1)
    hits = result["structuredContent"]["result"]
    assert len(hits) == 1 and hits[0]["id"] == "destinations/kafka"
    assert call(client, "search_docs", query="  ")["isError"]


# --- the site ----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("path", "status", "body"),
    [
        ("/", 200, "home"),
        ("/operations/retries", 200, "retries"),
        ("/operations/", 200, "ops"),
        ("/nope", 404, "missing"),
        ("/healthz", 200, "ok"),
    ],
)
def test_site_paths(client: TestClient, path: str, status: int, body: str) -> None:
    response = client.get(path)
    assert response.status_code == status and body in response.text


def test_markdown_and_caching(client: TestClient) -> None:
    page = client.get("/agent/latest/pages/operations/retries.md")
    assert page.headers["content-type"].startswith("text/markdown")
    assert "max-age=300" in page.headers["cache-control"]
    asset = client.get("/assets/js/main.abc.js")
    assert "immutable" in asset.headers["cache-control"]
    assert json.loads(client.get("/agent/versions.json").text)["latest"] == "1.2.3"


def test_no_file_outside_the_site_is_served(site: Path) -> None:
    (site.parent / "secret.txt").write_text("no")
    assert static_file(site.resolve(), "../secret.txt") is None
    assert static_file(site.resolve(), "/../../etc/passwd") is None


def test_allowed_hosts_turn_the_host_check_on(site: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MCP_ALLOWED_HOSTS", "docs.example.com")
    with TestClient(create_app(site), base_url="http://evil.example") as c:
        response = c.post("/mcp", headers=HEADERS, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert response.status_code == 421 or response.status_code == 400
