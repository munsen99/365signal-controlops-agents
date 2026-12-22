#!/usr/bin/env python3
"""Merge the canonical MCP template into the live Cline MCP configuration.

Guarantees (identical on Linux and Windows):
  * ADDITIVE ONLY — servers already present in the live config are never
    modified or removed (this protects local credentials and tuned settings).
  * PROTECTED — the six pre-existing working servers (azure-devops,
    microsoft-learn, controlops-graph, github-Local, azure-readonly,
    controlops-rag) are never touched; the script aborts if a template
    ever contains one of them.
  * BACKUP FIRST — the live config is copied to ~/.cline/backups/ before any
    write (backups live outside Git).
  * IDEMPOTENT — re-running adds 0 servers and changes nothing else.
  * ATOMIC — the live file is written via a temp file + os.replace.

Platform handling:
  Linux   live: ~/.cline/data/settings/cline_mcp_settings.json
          memory: ~/.local/share/controlops/mcp-memory/memory.json
  Windows live: %USERPROFILE%\\.cline\\data\\settings\\cline_mcp_settings.json
          memory: %LOCALAPPDATA%\\controlops\\mcp-memory\\memory.json
"""
import argparse
import json
import os
import shutil
import sys
import tempfile
from datetime import datetime, timezone

PROTECTED = {
    "azure-devops", "microsoft-learn", "controlops-graph",
    "github-Local", "azure-readonly", "controlops-rag",
}

TEMPLATE_SERVERS = 12  # the Microsoft-sourced set catalogued in mcp-catalog.yaml


def live_path(platform: str) -> str:
    home = os.path.expanduser("~")
    return os.path.join(home, ".cline", "data", "settings", "cline_mcp_settings.json")


def memory_file_path(platform: str) -> str:
    if platform == "windows":
        base = os.environ.get("LOCALAPPDATA") or os.path.join(
            os.path.expanduser("~"), "AppData", "Local")
    else:
        base = os.environ.get("XDG_DATA_HOME") or os.path.join(
            os.path.expanduser("~"), ".local", "share")
    return os.path.join(base, "controlops", "mcp-memory", "memory.json")


def substitute_tokens(cfg, platform: str):
    """Deep-copy with __MEMORY_FILE_PATH__ resolved. __HF_TOKEN__ is LEFT as a
    placeholder on purpose: it must be replaced locally and never committed."""
    mem = memory_file_path(platform)

    def walk(obj):
        if isinstance(obj, dict):
            return {k: walk(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [walk(v) for v in obj]
        if isinstance(obj, str):
            return obj.replace("__MEMORY_FILE_PATH__", mem)
        return obj

    return walk(cfg)


def main() -> int:
    ap = argparse.ArgumentParser(description="Merge MCP template into live Cline config (additive-only).")
    ap.add_argument("--platform", choices=["linux", "windows"], required=True)
    ap.add_argument("--template", default=None, help="template JSON (default: platform template)")
    ap.add_argument("--live", default=None, help="live Cline MCP settings path")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    registry = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    template_path = args.template or os.path.join(
        registry, "mcp", "templates",
        "cline-mcp-settings.%s.json" % ("windows" if args.platform == "windows" else "linux"))
    live = args.live or live_path(args.platform)

    with open(template_path, encoding="utf-8") as f:
        tmpl = json.load(f)
    tmpl_servers = tmpl.get("mcpServers", {})
    leaked = PROTECTED & set(tmpl_servers)
    if leaked:
        print("ABORT: template contains protected servers: %s" % sorted(leaked), file=sys.stderr)
        return 2
    if len(tmpl_servers) != TEMPLATE_SERVERS:
        print("ABORT: template has %d servers, expected %d" % (len(tmpl_servers), TEMPLATE_SERVERS), file=sys.stderr)
        return 2

    live_cfg = {}
    if os.path.exists(live):
        with open(live, encoding="utf-8") as f:
            live_cfg = json.load(f)
    live_servers = live_cfg.setdefault("mcpServers", {})
    pre_map = dict(live_servers)

    added, preserved = [], []
    for name, cfg in tmpl_servers.items():
        if name in live_servers:
            preserved.append(name)  # never overwrite — keeps local credentials
            continue
        live_servers[name] = substitute_tokens(cfg, args.platform)
        added.append(name)

    # Verify protected servers are byte-identical to their pre-merge state.
    for p in sorted(PROTECTED):
        if p in pre_map:
            if p not in live_servers or live_servers[p] != pre_map[p]:
                print("ABORT: protected server %s was modified" % p, file=sys.stderr)
                return 3

    if args.dry_run:
        print("DRY-RUN: would add %d, preserve %d" % (len(added), len(preserved)))
        print("added: %s" % sorted(added))
        return 0

    if os.path.exists(live):
        backup_dir = os.path.join(os.path.expanduser("~"), ".cline", "backups")
        os.makedirs(backup_dir, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        backup = os.path.join(backup_dir, "cline_mcp_settings.%s.json" % stamp)
        shutil.copy2(live, backup)
        print("backup: %s" % backup)

    os.makedirs(os.path.dirname(live), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(live), prefix=".cline_mcp_", suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(live_cfg, f, indent=2)
        f.write("\n")
    try:
        shutil.copystat(live, tmp)
    except OSError:
        pass
    os.replace(tmp, live)

    print("merged: added=%d preserved=%d total=%d"
          % (len(added), len(preserved), len(live_servers)))
    print("added: %s" % sorted(added))
    print("preserved (never overwritten): %s" % sorted(preserved))
    print("live config: %s" % live)
    return 0


if __name__ == "__main__":
    sys.exit(main())