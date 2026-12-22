#!/usr/bin/env python3
"""Fill the # PHASE2D_ENTRIES marker in register_codex_skills.py with the
version-pinned catalogue entries generated from inventory-2d.json."""
import json, re, sys

INV = "/mnt/Storage/AI/Hermes/workspace/skills-registry/inventory-2d.json"
TARGET = "/mnt/Storage/AI/Hermes/workspace/skills-registry/scripts/register_codex_skills.py"

DEFER = {"migrate-to-codex", "openai-docs", "playwright-interactive", "hatch-pet",
         "create-statusline", "match-settings-to-the-task", "skill-installer"}
ALREADY = {"pdf", "review-agent", "skill-creator", "research-discovery"}

inv = json.load(open(INV))
rows = [r for r in inv["skills"] if r["name"] not in DEFER and r["name"] not in ALREADY]
assert len(rows) == 35, f"expected 35 new skills, got {len(rows)}"

lines = []
for r in sorted(rows, key=lambda r: r["name"]):
    tree = "CODEX_CURATED" if "/.curated/" in r["path"] else "CODEX_SYSTEM"
    lines.append(f'    "{r["name"]}": (os.path.join({tree}, "{r["name"]}"), "{r["skill_md_sha256"]}", "copy"),')
block = "\n".join(lines)

text = open(TARGET).read()
assert "# PHASE2D_ENTRIES" in text
text = text.replace("# PHASE2D_ENTRIES", block)
open(TARGET, "w").write(text)
print(f"inserted {len(rows)} entries")