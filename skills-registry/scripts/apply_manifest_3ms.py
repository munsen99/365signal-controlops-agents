#!/usr/bin/env python3
"""Phase 3 (MS): extend workspace/skills-registry/manifest.yaml with the 205
microsoft/skills entries, rewrite the header to Phase 3, add the
microsoft_skills source block, and append Phase 3 deferred notes.

Insertion points are located by content (never hardcoded line numbers):
  * header comment block  -> replaced (comment lines before `version:`)
  * sources.microsoft_skills -> inserted before the `  cline_lock:` line
  * skills block           -> 205 entries inserted before the top-level
                              `deferred:` line
  * deferred notes         -> appended at end of file

Validation: yaml.safe_load of the result; entry counts printed.
"""
import json
import os
import sys

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _portable

REGISTRY_DIR = _portable.registry_dir()
MANIFEST = os.path.join(REGISTRY_DIR, "manifest.yaml")
REPORT = os.path.join(REGISTRY_DIR, "ms-install-report-3ms.json")
MS_LOCAL_PATH = os.path.join(_portable.home(), ".codex", "vendor_imports", "skills-microsoft")
VENDOR_COMMIT_SHORT = "a50fc3f"
VENDOR_COMMIT = "a50fc3f32c922763fef923d8ce4623fd5badbf73"
LICENSE_SHA256 = "d9a1b1e30d633d5732ea18e3cba9538d293ebc53e1a9e4e96ab739e0c5c4f1cb"

HEADER_NEW = """\
# ControlOps shared skills registry manifest
# Status: Phase 3 — Microsoft skills imported additively: 205 skills from
# microsoft/skills@a50fc3f installed into ~/.agents/skills as disabled, joining
# the pre-existing Phase 2B/2C/2D entries ({pre} total entries, {dirs} skill dirs).
# Each installed skill is individually toggleable via the Cline Skills panel
# (persistence format is Cline's own: `disabled: true` SKILL.md frontmatter,
# verified in the saoudrizwan.claude-dev 4.1.30 bundle). Phase 2B:
# math-olympiad and building-pydantic-ai-agents installed into Hermes
# (dashboard-managed). Deferred skills are listed at the bottom with reasons.
"""

SOURCE_BLOCK = """\
  microsoft_skills:
    repo: https://github.com/microsoft/skills.git
    commit: {commit}
    local_path: {local_path}
    license: MIT (repo LICENSE sha256 {lic})
    note: >-
      216 SKILL.md files / 214 unique names; 205 installed as disabled.
      skill-creator skipped (collision with existing Cline skill — additive-only
      guarantee); 8 nested sub-skills not promoted (Cline discovery enumerates
      one level of ~/.agents/skills; they ship as content inside parent dirs);
      2 duplicate names (applicationinsights-web-ts, entra-agent-id) resolved
      plugin-tree-first.
"""

DEFERRED_NEW = """\
  # Phase 3 (MS) deferrals:
  - "skill-creator (microsoft/skills copy): SKIPPED — name collision with existing Cline skill-creator (Phase 2C); additive-only guarantee; MS copy remains in the vendor clone"
  - "finetuning, deploy-model, capacity, customize, preset, azure-kubernetes-app-deploy, azure-kubernetes-automatic-readiness, slack-to-teams: nested sub-skills NOT promoted to top level (Cline discovery enumerates one level of ~/.agents/skills); they ship verbatim as content inside their parent skill dirs"
"""


def ms_entry(e):
    name = e["name"]
    h = e["skill_md_sha256"]
    n = e["dest_file_count"]
    lines = [
        f"  - name: {name}",
        f"    origin: microsoft_skills(microsoft/skills@{VENDOR_COMMIT_SHORT})",
        "    classification: share",
        "    license: MIT (repo LICENSE; verified 2026-12-22)",
        "    priority: 7",
        "    targets: [cline]",
        "    status: approved-installed-disabled",
        "    cline:",
        f"      installed: true            # ~/.agents/skills/{name} (full dir: {n} files, verbatim copy + `disabled: true` frontmatter flag)",
        "      enabled: false             # SKILL.md frontmatter `disabled: true`; toggle via Cline Skills panel",
        "      invocation: blocked",
        f'      source_pin: "microsoft/skills @ {VENDOR_COMMIT_SHORT}; SKILL.md sha256 {h}"',
        '      dependency_readiness: "ready: runtime-agnostic guidance/scripts; no host prerequisites beyond those stated in SKILL.md"',
    ]
    if name == "azure-ai-projects-py":
        lines.append('      adaptation_note: "ADAPTER-NOTES.md shipped in the installed dir (Codex apply_patch references mapped to Cline file-edit tools)"')
    return lines


def main():
    rep = json.load(open(REPORT))
    installed = sorted(rep["installed"], key=lambda e: e["name"])
    assert len(installed) == 205, f"expected 205 installed, got {len(installed)}"

    with open(MANIFEST, "r", encoding="utf-8") as f:
        lines = f.read().split("\n")

    # locate anchors by content (never hardcoded line numbers)
    hdr_end = next(i for i, l in enumerate(lines) if l.startswith("version:"))
    assert hdr_end >= 9, "header shorter than expected"
    cline_lock_idx = next(i for i, l in enumerate(lines) if l == "  cline_lock:")
    deferred_idx = next(i for i, l in enumerate(lines) if l == "deferred:")
    pre_entries = sum(1 for l in lines if l.startswith("  - name:"))

    ms_block = [f"# Phase 3 (MS): 205 skills from microsoft/skills@{VENDOR_COMMIT_SHORT} (MIT; installed disabled):"]
    for e in installed:
        ms_block.extend(ms_entry(e))
    ms_block.append("")

    src_block = SOURCE_BLOCK.format(commit=VENDOR_COMMIT, lic=LICENSE_SHA256,
                                    local_path=MS_LOCAL_PATH).split("\n")
    header = [h for h in HEADER_NEW.format(pre=pre_entries + 205, dirs=247).split("\n") if h != ""]

    out = []
    out.extend(header)                            # replaces old comment block
    out.extend(lines[hdr_end:cline_lock_idx])       # version/generated + sources up to cline_lock
    out.extend(src_block)                           # microsoft_skills source block
    out.extend(lines[cline_lock_idx:deferred_idx])   # rest of sources + skills entries
    out.extend(ms_block)                             # 205 MS entries
    out.extend(lines[deferred_idx:])                  # deferred block
    out.append(DEFERRED_NEW.rstrip("\n"))             # Phase 3 deferred notes at EOF

    text = "\n".join(out)
    with open(MANIFEST, "w", encoding="utf-8") as f:
        f.write(text)

    # validate
    doc = yaml.safe_load(open(MANIFEST, "r", encoding="utf-8"))
    n_skills = len(doc["skills"])
    ms_names = {e["name"] for e in installed}
    man_names = {e["name"] for e in doc["skills"]}
    assert ms_names <= man_names, "some MS entries missing from manifest"
    assert "microsoft_skills" in doc["sources"], "source block missing"
    print(f"manifest updated: skills entries {pre_entries} -> {n_skills} (+{n_skills - pre_entries})")
    print(f"deferred notes appended: {len(doc['deferred'])} total")
    print("yaml.safe_load: OK")
    for e in doc["skills"]:
        if e["name"] in ms_names:
            assert e["origin"].startswith("microsoft_skills(")
            assert e["cline"]["installed"] is True and e["cline"]["enabled"] is False
            assert e["status"] == "approved-installed-disabled"
    print(f"all {len(ms_names)} MS entries validated (origin/installed/enabled/status)")


if __name__ == "__main__":
    main()

