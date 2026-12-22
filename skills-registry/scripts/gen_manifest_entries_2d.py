#!/usr/bin/env python3
"""Phase 2D: generate the 35-skill YAML block for manifest.yaml from
inventory-2d.json. Writes <tmpdir>/manifest-2d-block.yaml."""
import json, os, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _portable

REG = _portable.registry_dir()
DEFER = {"migrate-to-codex", "openai-docs", "playwright-interactive", "hatch-pet",
         "create-statusline", "match-settings-to-the-task", "skill-installer"}
ALREADY = {"pdf", "review-agent", "skill-creator", "research-discovery"}

sys.path.insert(0, os.path.join(REG, "scripts"))
import register_codex_skills as R

inv = json.load(open(os.path.join(REG, "inventory-2d.json")))
rows = [r for r in inv["skills"] if r["name"] not in DEFER and r["name"] not in ALREADY]
assert len(rows) == 35, len(rows)
by_name = {r["name"]: r for r in rows}

def dep_readiness(name):
    if name.startswith("figma"):
        return "not-ready: requires Figma MCP server configured in Cline (not configured on this host)"
    if name.startswith("notion"):
        return "not-ready: requires Notion MCP server configured in Cline (not configured on this host)"
    if name == "linear":
        return "not-ready: requires Linear MCP server; upstream `codex mcp add` is Codex-specific - use Cline MCP settings"
    if name == "sentry":
        return "not-ready: requires Sentry MCP server configured in Cline (not configured on this host)"
    if name in ("speech", "transcribe", "imagegen"):
        return "not-ready at runtime: requires OPENAI_API_KEY (absent on this host; not provisioned by this phase)"
    if name == "playwright":
        return "not-ready at runtime: requires Playwright browsers (`npx playwright install chromium`)"
    if name == "winui-app":
        return "platform-limited: building/running requires a Windows host; reference guidance only on Linux"
    if name in ("gh-address-comments", "gh-fix-ci"):
        return "ready-with-auth: requires authenticated `gh` CLI at use time"
    if name.endswith("-deploy"):
        return "ready-with-auth: requires vendor CLI authentication at use time"
    return "ready: runtime-agnostic guidance/scripts; no host prerequisites beyond those stated in SKILL.md"

def entry_yaml(r, priority=7, targets="[cline]"):
    name = r["name"]
    tree = "openai/skills @ 49f948f" if "codex_curated" in r["tree"] else "codex-cli 0.177.1 system tree"
    lic = "Apache-2.0 (license file shipped; verified 2026-12-22)" if r["has_license"] else "none shipped"
    lines = [
        f"  - name: {name}",
        f"    origin: {r['tree']}",
        "    classification: share",
        f"    license: {lic}",
        f"    priority: {priority}",
        f"    targets: {targets}",
        "    status: approved-installed-disabled",
        "    cline:",
        f"      installed: true            # ~/.agents/skills/{name} (full dir: {r['file_count']} files, verbatim copy + `disabled: true` frontmatter flag)",
        "      enabled: false             # SKILL.md frontmatter `disabled: true`; toggle via Cline Skills panel",
        "      invocation: blocked",
        f"      source_pin: \"{tree}; SKILL.md sha256 {r['skill_md_sha256']}\"",
        f"      dependency_readiness: \"{dep_readiness(name)}\"",
    ]
    if name in R.ADAPT_NOTES:
        lines.append("      adaptation_note: \"ADAPTER-NOTES.md shipped in the installed dir (Codex-runtime references mapped)\"")
    return "\n".join(lines)

out = ["# --- Phase 2D batch (35 skills, generated from inventory-2d.json 2026-12-22) ---"]
out += [entry_yaml(r) for r in sorted(rows, key=lambda r: r["name"])]
open(os.path.join(tempfile.gettempdir(), "manifest-2d-block.yaml"), "w").write("\n".join(out) + "\n")
json.dump(sorted(by_name), open(os.path.join(tempfile.gettempdir(), "manifest-2d-names.json"), "w"))
print("generated 35 entries; security-* present:", sorted(n for n in by_name if n.startswith("security")))