#!/usr/bin/env python3
"""Phase 3 (MS): import every skill from microsoft/skills into Cline's global
skills dir (~/.agents/skills) as installed-but-disabled, additively.

Source: github.com/microsoft/skills @ a50fc3f32c922763fef923d8ce4623fd5badbf73
(local clone: ~/.codex/vendor_imports/skills-microsoft; repo LICENSE sha256
d9a1b1e30d633d5732ea18e3cba9538d293ebc53e1a9e4e96ab739e0c5c4f1cb).

Inventory: inventory-ms.json (216 SKILL.md files, 214 unique names).

Policy decisions (recorded 2026-12-22; see VALIDATION-REPORT-3MS.md):

1. Canonical-source precedence — plugin tree first.
   `.github/plugins/<plugin>/skills/<name>` (195 real dirs) wins over
   `.github/skills/<name>` (13 real dirs) for the two duplicate names:
   * applicationinsights-web-ts: byte-identical in both locations.
   * entra-agent-id: DIVERGED. Plugin copy is v1.1.1 (7 files incl.
     obo-blueprint-setup.md, runtime-token-exchange.md,
     sdk-sidecar-deployment.md); .github/skills copy is an older 4-file
     strict subset. Plugin copy (superset, newer) wins.
2. skill-creator collision -> SKIP the microsoft copy. An existing Cline
   skill-creator (Phase 2C) is already installed; the additive-only guarantee
   means we never overwrite it. Recorded in manifest `deferred:` instead.
3. 8 nested sub-skills are NOT promoted to top level:
   finetuning, deploy-model, capacity, customize, preset (under
   azure-skills/skills/microsoft-foundry[/models]), azure-kubernetes-app-deploy,
   azure-kubernetes-automatic-readiness (under azure-kubernetes), slack-to-teams
   (under teams-app-developer). Cline's global discovery enumerates ONE level of
   ~/.agents/skills (readdir -> <name>/SKILL.md); nested SKILL.md files are
   never registered. They ship verbatim as content inside their parent skill
   dirs. Promoting them would also pollute the global namespace with generic
   names (finetuning, capacity, customize, preset, ...).
4. Symlinks are never copied. .github/skills/* (48),
   .github/plugins/microsoft-foundry/skills/* (11) and .opencode/* (1) are
   redundant re-exports into the plugin trees; the installer reads only real
   directories from the canonical trees (asserted per source).
5. Each installed SKILL.md gets `disabled: true` injected into its YAML
   frontmatter — Cline's own persistence format (parser reads
   `disabled ?? (enabled === false)`). Injection is idempotent and line-based
   (inserted before the closing `---`).
6. azure-ai-projects-py references the Codex `apply_patch` tool (the only
   runtime-token hit in the whole inventory); an ADAPTER-NOTES.md is added
   alongside (additive; SKILL.md itself stays verbatim except the disabled flag).

Install set: 206 unique top-level names - skill-creator = **205 skills**.

Usage:
    python3 install_ms_skills.py            # snapshot (first run) + install (idempotent)
    python3 install_ms_skills.py --verify   # validate installed state only
    python3 install_ms_skills.py --rollback # remove the 205 managed dirs
"""
import argparse
import hashlib
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _portable

HOME = _portable.home()
CLINE_SKILLS_DIR = os.path.join(HOME, ".agents", "skills")
AGENTS_DIR = os.path.join(HOME, ".agents")
MS_CLONE = os.path.join(HOME, ".codex", "vendor_imports", "skills-microsoft")
REGISTRY_DIR = _portable.registry_dir()
INVENTORY = os.path.join(REGISTRY_DIR, "inventory-ms.json")
SNAPSHOT = os.path.join(REGISTRY_DIR, "pre-install-snapshot-3ms.json")
REPORT = os.path.join(REGISTRY_DIR, "ms-install-report-3ms.json")

VENDOR_COMMIT = "a50fc3f32c922763fef923d8ce4623fd5badbf73"
LICENSE_SHA256 = "d9a1b1e30d633d5732ea18e3cba9538d293ebc53e1a9e4e96ab739e0c5c4f1cb"

# Names that must never be created/overwritten by this script.
# skill-creator: existing Cline skill (Phase 2C) — additive-only guarantee.
PROTECTED = {"skill-creator"}

# ADAPTER-NOTES for skills carrying runtime-specific tool references.
ADAPT_NOTES = {
    "azure-ai-projects-py": (
        "# Cline adapter notes\n\nImported verbatim from microsoft/skills@a50fc3f. "
        "The skill references the `apply_patch` tool, which is a Codex-runtime "
        "specific capability and does not exist in Cline. In Cline, perform the "
        "same file mutations with Cline's native file-edit tools "
        "(write_to_file / replace_in_file / insert_content_into_file). Everything "
        "else in the skill is runtime-agnostic guidance."
    ),
}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def inject_disabled_frontmatter(text):
    """Insert ``disabled: true`` into the YAML frontmatter (Cline's own toggle
    format). Idempotent: if a top-level ``disabled:`` key exists, leave it."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        raise ValueError("SKILL.md does not start with a YAML frontmatter delimiter")
    closing = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            closing = i
            break
    if closing is None:
        raise ValueError("SKILL.md frontmatter is not closed")
    for i in range(1, closing):
        if lines[i].startswith("disabled:"):
            return text  # already present; do not second-guess the state
    lines.insert(closing, "disabled: true")
    return "\n".join(lines)


def build_install_map(inv):
    """name -> (depth, source_dir, entry).

    Depth 3 = .github/skills/<name>; depth 5 = .github/plugins/<P>/skills/<name>;
    depth >= 6 = nested sub-skill (content only, not promoted). Plugin tree
    wins the two duplicate names (policy decision 1).
    """
    best = {}          # name -> (depth, source_dir, entry)
    nested = []        # nested sub-skills (content only)
    for s in inv["skills"]:
        depth = len(s["relpath"].split("/"))
        name = s["fm_name"]
        src = os.path.join(MS_CLONE, s["relpath"])
        if depth >= 6:
            nested.append((name, s["relpath"]))
            continue
        if name in PROTECTED:
            continue
        if not s.get("frontmatter_ok"):
            raise RuntimeError(f"inventory says frontmatter invalid: {s['relpath']}")
        if not os.path.isdir(src) or os.path.islink(src):
            raise RuntimeError(f"source is not a real directory: {src}")
        if name not in best:
            best[name] = (depth, src, s)
        else:
            cur_depth, cur_src, cur_entry = best[name]
            # plugin-first: depth 5 (plugins) beats depth 3 (.github/skills)
            if depth == 5 and cur_depth == 3:
                best[name] = (depth, src, s)
    return best, nested


def snapshot_agents():
    """Write the pre-install snapshot (first run wins; never clobber evidence)."""
    if os.path.exists(SNAPSHOT):
        n = len(json.load(open(SNAPSHOT)))
        print(f"snapshot already exists ({n} entries): {SNAPSHOT} — keeping it")
        return
    snap = {}
    for dirpath, dirnames, filenames in os.walk(AGENTS_DIR):
        dirnames[:] = [d for d in dirnames if d != ".git"]
        for f in filenames:
            p = os.path.join(dirpath, f)
            rel = os.path.relpath(p, AGENTS_DIR)
            snap[rel] = sha256_file(p)
    with open(SNAPSHOT, "w", encoding="utf-8") as f:
        json.dump(snap, f, indent=1, sort_keys=True)
    print(f"pre-install snapshot written: {len(snap)} files -> {SNAPSHOT}")



def install(best):
    os.makedirs(CLINE_SKILLS_DIR, exist_ok=True)
    installed, skipped = [], []
    files_added = 0
    for name in sorted(best):
        _depth, src, entry = best[name]
        dest = os.path.join(CLINE_SKILLS_DIR, name)
        if os.path.exists(dest):
            skill_md = os.path.join(dest, "SKILL.md")
            if not os.path.isfile(skill_md):
                raise FileExistsError(f"collision: {dest} exists but has no SKILL.md")
            with open(skill_md, "r", encoding="utf-8") as f:
                if "disabled: true" not in f.read():
                    raise RuntimeError(f"collision: {dest} installed but not disabled")
            skipped.append(name)
            continue
        shutil.copytree(src, dest, symlinks=False)  # dereference (sources are real dirs)
        skill_md = os.path.join(dest, "SKILL.md")
        with open(skill_md, "r", encoding="utf-8") as f:
            text = f.read()
        _portable.write_text_lf(skill_md, inject_disabled_frontmatter(text))
        notes = ADAPT_NOTES.get(name)
        if notes:
            with open(os.path.join(dest, "ADAPTER-NOTES.md"), "w", encoding="utf-8") as f:
                f.write(notes)
        n_files = sum(len(fs) for _, _, fs in os.walk(dest))
        files_added += n_files
        installed.append((name, entry["skill_md_sha256"], entry["file_count"], n_files))
    report = {
        "vendor_commit": VENDOR_COMMIT,
        "installed": [{"name": n, "skill_md_sha256": h, "src_file_count": fc, "dest_file_count": dfc}
                      for n, h, fc, dfc in installed],
        "skipped_already_installed": sorted(skipped),
        "skipped_collision": sorted(PROTECTED),
        "nested_not_promoted": sorted(nested_names),
        "files_added_this_run": files_added,
    }
    with open(REPORT, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=1, sort_keys=True)
    print(f"installed this run: {len(installed)}; skipped (already installed): {len(skipped)}")
    print(f"report -> {REPORT}")
    verify(best)


def verify(best):
    """Validate installed state: frontmatter parses, disabled==true, name/description present."""
    import yaml
    ok = True
    failures = []
    for name in sorted(best):
        skill_md = os.path.join(CLINE_SKILLS_DIR, name, "SKILL.md")
        if not os.path.isfile(skill_md):
            failures.append(f"{name}: not installed")
            ok = False
            continue
        with open(skill_md, "r", encoding="utf-8") as f:
            text = f.read()
        lines = text.split("\n")
        closing = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
        if closing is None:
            failures.append(f"{name}: no frontmatter")
            ok = False
            continue
        try:
            fm = yaml.safe_load("\n".join(lines[1:closing]))
        except yaml.YAMLError as e:
            failures.append(f"{name}: frontmatter YAML error: {e}")
            ok = False
            continue
        if fm.get("name") != name or not fm.get("description"):
            failures.append(f"{name}: frontmatter name/description invalid: {fm.get('name')!r}")
            ok = False
        if fm.get("disabled") is not True:
            failures.append(f"{name}: disabled is not true (got {fm.get('disabled')!r})")
            ok = False
    # protected skills must still exist
    for name in sorted(PROTECTED):
        p = os.path.join(CLINE_SKILLS_DIR, name, "SKILL.md")
        if not os.path.isfile(p):
            failures.append(f"protected skill missing: {name}")
            ok = False
    dirs = sorted(d for d in os.listdir(CLINE_SKILLS_DIR) if os.path.isdir(os.path.join(CLINE_SKILLS_DIR, d)))
    print(f"skill dirs now: {len(dirs)} ({len(dirs) - len(best)} pre-existing + {len(best)} MS)")
    if failures:
        print(f"VERIFICATION FAILURES ({len(failures)}):", file=sys.stderr)
        for f in failures[:20]:
            print("  " + f, file=sys.stderr)
        sys.exit(1)
    print(f"verification PASSED: {len(best)} MS skills installed, all disabled:true, frontmatter valid")


def rollback():
    if not os.path.exists(REPORT):
        print("no report found; nothing to roll back", file=sys.stderr)
        sys.exit(1)
    rep = json.load(open(REPORT))
    removed = []
    for e in rep["installed"]:
        dest = os.path.join(CLINE_SKILLS_DIR, e["name"])
        if os.path.isdir(dest):
            shutil.rmtree(dest)
            removed.append(e["name"])
    print(f"rolled back (removed {len(removed)} dirs)")
    print("NOTE: pre-existing Cline skills untouched; .skill-lock.json never modified.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Phase 3 (MS): microsoft/skills -> Cline")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--verify", action="store_true", help="validate installed state only")
    g.add_argument("--rollback", action="store_true", help="remove the managed installs")
    args = ap.parse_args()
    inv = json.load(open(INVENTORY))
    # pin guard: repo LICENSE hash must match the inventory record.
    # Normalised (CRLF->LF) comparison: pins are canonical LF hashes; on
    # Windows with core.autocrlf=true the checkout materialises CRLF bytes.
    lic = os.path.join(MS_CLONE, "LICENSE")
    if _portable.sha256_file_lf(lic) != inv.get("repo_license_sha256", LICENSE_SHA256):
        print("LICENSE hash drift — aborting", file=sys.stderr)
        sys.exit(1)
    best, nested = build_install_map(inv)
    nested_names = sorted(n for n, _ in nested)
    print(f"install map: {len(best)} unique top-level names; {len(nested)} nested sub-skills (not promoted)")
    if args.verify:
        verify(best)
    elif args.rollback:
        rollback()
    else:
        snapshot_agents()
        install(best)

