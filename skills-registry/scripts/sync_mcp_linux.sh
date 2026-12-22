#!/usr/bin/env bash
# Synchronise the canonical MCP template into the live Cline MCP configuration
# on Linux. Additive-only, idempotent, backs up first. See MCP-README.md.
#
# Usage:
#   scripts/sync_mcp_linux.sh              # merge into ~/.cline/data/settings/cline_mcp_settings.json
#   scripts/sync_mcp_linux.sh --dry-run   # preview
#   CLINE_MCP_SETTINGS=/path/to.json scripts/sync_mcp_linux.sh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MERGE="$SCRIPT_DIR/merge_mcp_config.py"

command -v python3 >/dev/null 2>&1 || { echo "ERROR: python3 not found on PATH" >&2; exit 1; }
[[ -f "$MERGE" ]] || { echo "ERROR: $MERGE missing" >&2; exit 1; }

if [[ -n "${CLINE_MCP_SETTINGS:-}" ]]; then
  exec python3 "$MERGE" --platform linux --live "$CLINE_MCP_SETTINGS" "$@"
else
  exec python3 "$MERGE" --platform linux "$@"
fi