#!/usr/bin/env python3
"""Phase 2D dependency scan: per-skill MCP/tool/CLI requirements (read-only)."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
inv = json.load(open(os.path.join(HERE, "..", "inventory-2d.json")))
MCP_RE = re.compile(r"(use_figma|figma_[a-z_]+|notion_[a-z_]+|linear_[a-z_]+|sentry_[a-z_]+|mcp__[a-z_]+|js_repl|goal[a-z_]*tool|imagegen|web\.search|codex_[a-z_]+)", re.I)
CLI_RE = re.compile(r"\b(gh|wrangler|vercel|netlify|render|sentry|npx|uv|uvx|ffmpeg|ffprobe|dotnet|playwright|curl|jq|whisper|sox|espeak|spd-say|pip|python3|node|npm|openai)\b")
for r in inv["skills"]:
    d = r.get("path", "")
    if not d or not os.path.isdir(d):
        continue
    mcps, clis = set(), set()
    for root, _dirs, files in os.walk(d):
        for fn in files:
            if not fn.endswith((".md", ".yaml", ".yml", ".py", ".sh", ".json", ".toml", ".txt")):
                continue
            try:
                t = open(os.path.join(root, fn), encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            mcps.update(MCP_RE.findall(t))
            clis.update(c.lower() for c in CLI_RE.findall(t))
    print(f"{r['name']:35s} MCP={sorted(mcps)[:8]} CLI={sorted(clis)[:12]}")