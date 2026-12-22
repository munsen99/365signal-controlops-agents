#!/usr/bin/env python3
"""Phase 3 (MS) inventory: audit every skill in the microsoft/skills clone for
Cline compatibility and deduplicate across Microsoft plugin directories.

Read-only w.r.t. the vendor clone. Emits JSON to
``skills-registry/inventory-ms.json`` plus a console summary.

Per-skill checks (mirrors inventory_2d.py conventions):
  * SKILL.md frontmatter validity (name + description present, YAML parses)
  * sha256 of SKILL.md (version pin / drift detection)
  * license presence (repo-level LICENSE + per-skill files)
  * runtime/dependency token scan
  * name collisions vs existing Cline skills (~/.agents/skills)
  * duplicate-name resolution across plugin dirs (identical vs divergent)
"""
import hashlib
import json
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _portable

HOME = _portable.home()
MS_REPO = os.path.join(HOME, ".codex", "vendor_imports", "skills-microsoft")
CLINE_SKILLS_DIR = os.path.join(HOME, ".agents", "skills")
REGISTRY_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

RUNTIME_TOKENS = [
    r"\$CODEX_HOME", r"\bcodex\b", r"CODEX_", r"apply_patch",
    r"~/.codex", r"\.codex/",
]
DEP_TOKENS = [
    r"\bmcp\b", r"MCP", r"\bnpx\b", r"\buv\b", r"\bpip\b", r"npm ",
    r"az login", r"az ", r"azure", r"kusto", r"powershell", r"pwsh",
    r"figma", r"notion", r"linear", r"sentry", r"vercel", r"netlify",
    r"cloudflare", r"render", r"whisper", r"ffmpeg", r"playwright",
    r"openai", r"anthropic", r"API_KEY", r"api key",
]


def sha256_file(path):
    """CRLF-normalised SHA-256 (see _portable): the recorded pins are canonical
    LF hashes, so re-running the inventory on Windows reproduces them exactly
    instead of hashing platform-translated CRLF bytes."""
    return _portable.sha256_file_lf(path)


def parse_frontmatter(text):
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None, "no leading '---' delimiter"
    closing = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            closing = i
            break
    if closing is None:
        return None, "frontmatter not closed"
    try:
        import yaml
        fm = yaml.safe_load("\n".join(lines[1:closing]))
    except Exception as e:  # noqa: BLE001
        return None, f"YAML error: {e}"
    if not isinstance(fm, dict):
        return None, "frontmatter is not a mapping"
    return fm, None


def scan_tokens(text):
    rt = sorted({t for t in RUNTIME_TOKENS if re.search(t, text)})
    dp = sorted({t for t in DEP_TOKENS if re.search(t, text)})
    return rt, dp


def find_skill_dirs(repo):
    """Return (skill_name, dir, relpath) for every directory containing SKILL.md."""
    out = []
    for root, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if d != ".git"]
        if "SKILL.md" in files:
            rel = os.path.relpath(root, repo)
            out.append((os.path.basename(root), root, rel))
    return out


def main():
    if not os.path.isdir(MS_REPO):
        print(f"MISSING REPO CLONE: {MS_REPO}", file=sys.stderr)
        sys.exit(1)
    existing_cline = set(os.listdir(CLINE_SKILLS_DIR)) if os.path.isdir(CLINE_SKILLS_DIR) else set()
    repo_license = os.path.join(MS_REPO, "LICENSE")
    repo_license_sha = sha256_file(repo_license) if os.path.isfile(repo_license) else None

    located = find_skill_dirs(MS_REPO)
    recs = []
    for name, d, rel in sorted(located, key=lambda t: t[2]):
        skill_md = os.path.join(d, "SKILL.md")
        rec = {"dir_name": name, "path": d, "relpath": rel}
        with open(skill_md, "r", encoding="utf-8", errors="replace") as f:
            text = f.read()
        rec["skill_md_sha256"] = sha256_file(skill_md)
        fm, err = parse_frontmatter(text)
        if err:
            rec["frontmatter_ok"] = False
            rec["frontmatter_error"] = err
        else:
            rec["frontmatter_ok"] = True
            rec["fm_name"] = fm.get("name")
            rec["fm_description"] = (fm.get("description") or "")[:300]
            rec["fm_keys"] = sorted(str(k) for k in fm.keys())
            rec["name_matches_dir"] = fm.get("name") == name
        full_text = text
        files = []
        for root, _dirs, fnames in os.walk(d):
            for fn in sorted(fnames):
                files.append(os.path.relpath(os.path.join(root, fn), d))
                if fn.endswith((".md", ".yaml", ".yml", ".txt", ".py", ".sh", ".json", ".toml", ".ps1", ".ts", ".js")):
                    p = os.path.join(root, fn)
                    try:
                        with open(p, "r", encoding="utf-8", errors="replace") as fh:
                            full_text += "\n" + fh.read()
                    except OSError:
                        pass
        rt, dp = scan_tokens(full_text)
        rec["runtime_tokens"] = rt
        rec["dep_tokens"] = dp
        rec["files"] = sorted(files)
        rec["file_count"] = len(files)
        rec["has_local_license"] = any(re.match(r"license", f, re.I) for f in files)
        rec["collision_existing_cline"] = name in existing_cline
        recs.append(rec)

    # --- duplicate-name analysis (same logical skill in multiple plugin dirs) ---
    by_name = defaultdict(list)
    for r in recs:
        key = r.get("fm_name") or r["dir_name"]
        by_name[key].append(r)
    dup_groups = {}
    for key, group in sorted(by_name.items()):
        if len(group) > 1:
            hashes = sorted({g["skill_md_sha256"] for g in group})
            dup_groups[key] = {
                "count": len(group),
                "identical": len(hashes) == 1,
                "sha256_variants": hashes,
                "locations": sorted(g["relpath"] for g in group),
            }

    collisions = sorted({r["dir_name"] for r in recs if r["collision_existing_cline"]})
    out = {
        "repo": "https://github.com/microsoft/skills.git",
        "local_clone": MS_REPO,
        "repo_license_sha256": repo_license_sha,
        "total_skill_md": len(recs),
        "unique_names": len(by_name),
        "duplicate_name_groups": dup_groups,
        "collisions_with_existing_cline": collisions,
        "skills": recs,
    }
    dest = os.path.join(REGISTRY_DIR, "inventory-ms.json")
    with open(dest, "w") as f:
        json.dump(out, f, indent=2)

    print(f"SKILL.md files found: {len(recs)}")
    print(f"unique logical names (by frontmatter name): {len(by_name)}")
    print(f"duplicate-name groups: {len(dup_groups)}")
    for key, info in sorted(dup_groups.items()):
        print(f"  DUP {key}: x{info['count']} identical={info['identical']} at {info['locations']}")
    print(f"collisions with existing Cline skills: {collisions}")
    invalid = [r["dir_name"] for r in recs if not r.get("frontmatter_ok")]
    print(f"invalid frontmatter: {invalid if invalid else 'none'}")
    nofm_name = [r["dir_name"] for r in recs if r.get("frontmatter_ok") and not r.get("fm_name")]
    print(f"valid frontmatter but no fm name: {nofm_name if nofm_name else 'none'}")
    mismatch = [r["dir_name"] for r in recs if r.get("frontmatter_ok") and r.get("name_matches_dir") is False]
    print(f"fm name != dir name: {len(mismatch)} -> {mismatch[:20]}")
    print(f"inventory written: {dest}")


if __name__ == "__main__":
    main()