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
import os
import re
import sys

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _portable

REGISTRY = os.path.join(_portable.registry_dir(), "manifest.yaml")
LOCK = os.path.join(_portable.home(), ".agents", ".skill-lock.json")

HOME = _portable.home()
ORIGIN_GLOBS = {
    "codex_vendor": os.path.join(HOME, ".codex", "vendor_imports", "skills", "skills", ".curated", "{name}", "SKILL.md"),
    "codex_system": os.path.join(HOME, ".codex", "skills", ".system", "{name}", "SKILL.md"),
    "cline": os.path.join(HOME, ".agents", "skills", "{name}", "SKILL.md"),
    "project": None,  # resolved manually below
}

# Deployment scope: research-discovery / 365signal-research / idle-research
# have canonical sources in the Linux/Hermes 365signal-research workspace
# only. On Windows these are SKIPPED — PLATFORM EXCLUDED (a deliberate
# deployment-scope decision, never a validation failure). On Linux the
# original canonical paths and behaviour are preserved exactly.
if _portable.IS_WINDOWS:
    PROJECT_SKILLS = {}
else:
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
    if os.path.isfile(LOCK):
        lock = json.load(open(LOCK, encoding="utf-8"))
    else:
        print(f"NOTE: no Cline lock file at {LOCK} — lock-hash comparison skipped")
        lock = {}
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
        if path is None and _portable.is_platform_excluded(name):
            _portable.skip_report(name)
            continue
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
