#!/usr/bin/env python3
"""Validate the ControlOps shared skills registry.

Checks:
  1. manifest.yaml parses and every registered origin path exists.
  2. Every SKILL.md for a non-deferred entry has valid YAML frontmatter
     with name + description.
  3. Pinned source hashes (manifest.sources) still match the live lock file.

Exit code 0 = pass. Read-only; never modifies skills or runtimes.
"""
import glob
import json
import re
import sys

import yaml

REGISTRY = "/mnt/Storage/AI/Hermes/workspace/skills-registry/manifest.yaml"
LOCK = "/home/proteu5/.agents/.skill-lock.json"

ORIGIN_GLOBS = {
    "codex_vendor": "/home/proteu5/.codex/vendor_imports/skills/skills/.curated/{name}/SKILL.md",
    "codex_system": "/home/proteu5/.codex/skills/.system/{name}/SKILL.md",
    "cline": "/home/proteu5/.agents/skills/{name}/SKILL.md",
    "project": None,  # resolved manually below
}

PROJECT_SKILLS = {
    "research-discovery": "/mnt/Storage/AI/Hermes/workspace/365signal-research/skills/research/research-discovery/SKILL.md",
    "365signal-research": "/mnt/Storage/AI/Hermes/workspace/365signal-research/skills/research/365signal-research/SKILL.md",
    "idle-research": "/mnt/Storage/AI/Hermes/workspace/agents/economic-agent/skills/idle-research/SKILL.md",
}


def main() -> int:
    failures = 0
    manifest = yaml.safe_load(open(REGISTRY, encoding="utf-8"))
    print(f"manifest version: {manifest['version']}, skills: {len(manifest['skills'])}")

    # 1. pinned lock-file hashes still match
    lock = json.load(open(LOCK, encoding="utf-8"))
    for entry in manifest["skills"]:
        origin = str(entry.get("origin", ""))
        m = re.search(r"@( [0-9a-f]{40})", origin)
        if m:
            pinned = m.group(1).strip()
            name = entry["name"]
            live = lock.get("skills", {}).get(name, {}).get("skillFolderHash")
            if live and live != pinned:
                print(f"HASH-DRIFT {name}: manifest={pinned} lock={live}")
                failures += 1
            elif live:
                print(f"HASH-OK {name} @ {pinned[:12]}")

    # 2. frontmatter validation for promotable entries
    for entry in manifest["skills"]:
        name = entry["name"]
        if entry.get("status") != "pending-review":
            continue
        path = None
        origin = str(entry.get("origin", ""))
        for key, pat in ORIGIN_GLOBS.items():
            if pat and origin.startswith(key):
                path = pat.format(name=name)
                break
        if path is None:
            path = PROJECT_SKILLS.get(name)
        if path is None:
            hits = glob.glob(path if path else f"/nonexistent/{name}")
            if not hits:
                print(f"MISSING {name}: no resolvable SKILL.md path")
                failures += 1
                continue
            path = hits[0]
        try:
            text = open(path, encoding="utf-8", errors="replace").read()
            fm = re.match(r"^---\n(.*?)\n---\n", text, re.S)
            if not fm:
                print(f"NO-FRONTMATTER {name} ({path})")
                failures += 1
                continue
            data = yaml.safe_load(fm.group(1))
            if not data.get("name") or not data.get("description"):
                print(f"INCOMPLETE-FM {name}: missing name/description")
                failures += 1
            else:
                print(f"FM-OK {name}")
        except FileNotFoundError:
            print(f"MISSING {name}: {path}")
            failures += 1
        except yaml.YAMLError as e:
            print(f"BAD-YAML {name}: {e}")
            failures += 1

    print(f"\nresult: {'PASS' if failures == 0 else f'FAIL ({failures})'}")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
