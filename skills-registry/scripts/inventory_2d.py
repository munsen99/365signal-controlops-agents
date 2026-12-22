#!/usr/bin/env python3
"""Phase 2D inventory: audit every Codex skill (curated + system) for Cline
compatibility. Read-only. Emits JSON to stdout and a markdown table.

Checks per skill:
  * SKILL.md frontmatter validity (name + description present, YAML parses)
  * sha256 of SKILL.md (version pin / drift detection)
  * license file presence + type
  * runtime-specific tokens ($CODEX_HOME, codex-specific paths/commands)
  * external dependency signals (mcp, npx, uv, pip packages, CLIs)
  * name collision vs existing Cline skills (~/.agents/skills)
"""
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _portable

HOME = _portable.home()
CODEX_SYSTEM = os.path.join(HOME, ".codex", "skills", ".system")
CODEX_CURATED = os.path.join(HOME, ".codex", "vendor_imports", "skills", "skills", ".curated")
CLINE_SKILLS_DIR = os.path.join(HOME, ".agents", "skills")

RUNTIME_TOKENS = [
    r"\$CODEX_HOME", r"\bcodex\b", r"CODEX_", r"apply_patch",
    r"~/.codex", r"\.codex/",
]
DEP_TOKENS = [
    r"\bmcp\b", r"MCP", r"\bnpx\b", r"\buv\b", r"\bpip\b", r"npm ",
    r"figma", r"notion", r"linear", r"sentry", r"vercel", r"netlify",
    r"cloudflare", r"render", r"whisper", r"ffmpeg", r"playwright",
    r"poppler", r"pdftoppm", r"reportlab", r"pdfplumber", r"pypdf",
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


def audit_tree(tree_dir, tree_label):
    results = []
    if not os.path.isdir(tree_dir):
        print(f"MISSING TREE: {tree_dir}", file=sys.stderr)
        return results
    existing_cline = set(os.listdir(CLINE_SKILLS_DIR)) if os.path.isdir(CLINE_SKILLS_DIR) else set()
    for name in sorted(os.listdir(tree_dir)):
        d = os.path.join(tree_dir, name)
        if not os.path.isdir(d):
            continue
        skill_md = os.path.join(d, "SKILL.md")
        rec = {"name": name, "tree": tree_label, "path": d}
        if not os.path.isfile(skill_md):
            rec["frontmatter_ok"] = False
            rec["frontmatter_error"] = "SKILL.md missing"
            results.append(rec)
            continue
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
            rec["fm_description"] = (fm.get("description") or "")[:200]
            rec["fm_keys"] = sorted(str(k) for k in fm.keys())
            rec["name_matches_dir"] = fm.get("name") == name
        full_text = text
        for root, _dirs, files in os.walk(d):
            for fn in files:
                if fn.endswith((".md", ".yaml", ".yml", ".txt", ".py", ".sh", ".json", ".toml")):
                    p = os.path.join(root, fn)
                    try:
                        with open(p, "r", encoding="utf-8", errors="replace") as fh:
                            full_text += "\n" + fh.read()
                    except OSError:
                        pass
        rt, dp = scan_tokens(full_text)
        rec["runtime_tokens"] = rt
        rec["dep_tokens"] = dp
        files = []
        for root, _dirs, fnames in os.walk(d):
            for fn in sorted(fnames):
                files.append(os.path.relpath(os.path.join(root, fn), d))
        rec["files"] = sorted(files)
        rec["file_count"] = len(files)
        rec["has_license"] = any(re.match(r"license", f, re.I) for f in files)
        rec["collision_existing_cline"] = name in existing_cline
        results.append(rec)
    return results


def main():
    curated = audit_tree(CODEX_CURATED, "codex_curated(openai/skills@49f948f)")
    system = audit_tree(CODEX_SYSTEM, "codex_system(codex-cli 0.177.1)")
    all_recs = curated + system
    out = {"curated_count": len(curated), "system_count": len(system), "skills": all_recs}
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "inventory-2d.json"), "w") as f:
        json.dump(out, f, indent=2)
    # console summary
    for r in all_recs:
        flags = []
        if not r.get("frontmatter_ok"):
            flags.append("FM-INVALID:" + str(r.get("frontmatter_error")))
        if not r.get("name_matches_dir", True):
            flags.append("name!=dir")
        if not r.get("has_license"):
            flags.append("no-license")
        if r.get("collision_existing_cline"):
            flags.append("COLLISION")
        if r.get("runtime_tokens"):
            flags.append("runtime:" + ",".join(r["runtime_tokens"]))
        print(f"{r['tree'][:14]:14s} {r['name']:35s} files={r.get('file_count','?'):>3} {'; '.join(flags) if flags else 'clean'}")
    print(f"\ncurated={len(curated)} system={len(system)} total={len(all_recs)}")


if __name__ == "__main__":
    main()