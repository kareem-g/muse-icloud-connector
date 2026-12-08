#!/bin/sh
# Build the icloud-mcp server from the vendored source in src/ (no network
# needed: dependencies are vendored). Needs Go 1.26 or later.
# Writes the binary next to run.sh as ./icloud-mcp.
set -eu

ROOT="$(cd "$(dirname "$0")" && pwd)"
SRC="$ROOT/src"

if ! command -v go >/dev/null 2>&1; then
  echo "Go 1.26 or later is required to build the server: https://go.dev/dl/" >&2
  exit 1
fi

cd "$SRC"
GOFLAGS=-mod=vendor GOPROXY=off go build -trimpath -buildvcs=false \
  -ldflags='-s -w -X main.version=v1.11.0-vendored' \
  -o "$ROOT/icloud-mcp" ./cmd/icloud-mcp

"$ROOT/icloud-mcp" -version
echo "Built: $ROOT/icloud-mcp"
