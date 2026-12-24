#!/usr/bin/env bash
# Runs a docs image as OpenShift does (any UID, read-only root, a writable /tmp) and checks the
# site, llms.txt and the MCP server, at a host the image was not built for.
#   scripts/smoke_test_image.sh <image>
set -euo pipefail

image=$1
site=https://docs.smoke-test.example
name=reflowfy-docs-smoke-$$
trap 'code=$?; [ $code = 0 ] || docker logs "$name" || true; docker rm -f "$name" >/dev/null || true' EXIT

docker run -d --name "$name" -p 127.0.0.1::8080 --user 12345:0 --read-only --tmpfs /tmp \
  -e SITE_URL=$site "$image" >/dev/null
url=http://$(docker port "$name" 8080/tcp)

# Prints a page; a here-string below, not a pipe: grep -q closing a pipe early fails curl.
get() { curl -sf --noproxy '*' "$@"; }
check() { # <what> <expected text> <answer>
  grep -qF -- "$2" <<<"$3" || { echo "FAILED: $1 (no '$2' in the answer)" >&2; exit 1; }
  echo "ok: $1"
}

for _ in $(seq 30); do get "$url/healthz" >/dev/null && break; sleep 1; done
home=$(get "$url/")
check "home page" Reflowfy "$home"
check "home page links to SITE_URL" "$site/" "$home"
check "search index" /operations/retries "$(get "$url/search-index.json")"
check "llms.txt names the MCP server" "MCP server: $site/mcp" "$(get "$url/llms.txt")"
page=$(get -X POST "$url/mcp" \
  -H 'Accept: application/json, text/event-stream' -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"get_page","arguments":{"id":"retries"}}}')
check "MCP get_page" "# Retries" "$page"
check "MCP get_page links to SITE_URL" "$site/operations/retries" "$page"
