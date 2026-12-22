#!/usr/bin/env python3
"""Phase 2D: apply /tmp/manifest-2d-block.yaml to manifest.yaml.

- Rewrites the header comment (Phase 2C -> Phase 2D).
- Upgrades the three security-* pending-review entries in place (priority 3,
  targets [cline, hermes] preserved).
- Inserts the 35-entry block inside `skills:` (before the `deferred:` key).
- Rewrites the deferred section.
Validates the result with yaml.safe_load.
"""
import json, os, re, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _portable

REG = _portable.registry_dir()
MAN = os.path.join(REG, "manifest.yaml")
BLOCK = open(os.path.join(tempfile.gettempdir(), "manifest-2d-block.yaml")).read().rstrip("\n")
SECURITY = {"security-threat-model", "security-best-practices", "security-ownership-map"}

text = open(MAN).read()

old_header = """# ControlOps shared skills registry manifest
# Status: Phase 2C — pdf, review-agent, skill-creator, research-discovery (thin
# adapter) are APPROVED and INSTALLED into Cline as installed-but-disabled
# (activation via the Cline Skills panel toggle; persistence format is Cline's
# own: `disabled: true` SKILL.md frontmatter, verified in the
# saoudrizwan.claude-dev 4.1.30 bundle). Phase 2B: math-olympiad and
# building-pydantic-ai-agents installed into Hermes (dashboard-managed).
# All other entries remain pending review or deferred with reasons."""
new_header = """# ControlOps shared skills registry manifest
# Status: Phase 2D — the complete compatible openai/skills catalogue is exposed
# in Cline's Skills panel: 39 managed skills (Phase 2C: pdf, review-agent,
# skill-creator, research-discovery thin adapter; Phase 2D: +35 skills from
# openai/skills@49f948f curated tree and the codex-cli 0.177.1 system tree),
# each installed-but-disabled and individually toggleable via the Cline Skills
# panel (persistence format is Cline's own: `disabled: true` SKILL.md
# frontmatter, verified in the saoudrizwan.claude-dev 4.1.30 bundle). Phase 2B:
# math-olympiad and building-pydantic-ai-agents installed into Hermes
# (dashboard-managed). Deferred skills are listed at the bottom with reasons."""
assert old_header in text
text = text.replace(old_header, new_header)

# Upgrade the three security-* pending-review entries in place.
for name in sorted(SECURITY):
    old = re.compile(
        r"  - name: " + re.escape(name) + r"\n"
        r"    origin: codex_vendor\n"
        r"    classification: adapt\n"
        r"    license: Apache-2\.0 \(verified 2026-12-22\)\n"
        r"    priority: 3\n"
        r"    targets: \[cline, hermes\]\n"
        r"    status: pending-review\n")
    new = re.search(r"^  - name: " + re.escape(name) + r"\n(?:    .*\n)*", BLOCK, re.M)
    assert new, name
    text, n = old.subn(new.group(0), text)
    assert n == 1, (name, n)

# Insert the 35-entry block inside `skills:` — right before the `deferred:` key.
idx = text.index("\ndeferral_placeholder_missing") if False else text.index("\ndeferred:")
text = text[:idx] + "\n" + BLOCK + "\n" + text[idx:]

# Rewrite the deferred section (everything from `\ndeferral...`/`deferred:` to EOF).
idx = text.index("\ndeferred:")
new_def = """
deferred:
  # Phase 2D deferrals (7 skills) — hard Codex-runtime assumptions or no Cline-side equivalent:
  - "migrate-to-codex: Codex-specific migration tooling (CODEX_HOME, codex config); DEFER"
  - "openai-docs (both trees): Codex/ChatGPT product knowledge, runtime-specific; DEFER"
  - "playwright-interactive: requires the Codex js_repl feature (config.toml); DEFER until a Cline-side equivalent exists"
  - "hatch-pet: Codex TUI pet feature; DEFER"
  - "create-statusline: Codex TUI statusline; also ships no license file; DEFER"
  - "match-settings-to-the-task: Codex settings helper; also ships no license file; DEFER"
  - "skill-installer: Codex install flow; DEFER"
  # Superseded by Phase 2D (previously deferred in 2C, now installed disabled):
  - "security-threat-model, security-best-practices, security-ownership-map: INSTALLED in Phase 2D (disabled); MS-validation adaptation remains a future enhancement"
  - "figma*, notion*, linear, sentry, chatgpt-apps, winui-app, aspnet-core, yeet, cli-creator, cloudflare-deploy, netlify-deploy, render-deploy, vercel-deploy, define-goal, speech, transcribe, playwright, screenshot, jupyter-notebook, gh-address-comments, gh-fix-ci: INSTALLED in Phase 2D (disabled); dependency-readiness recorded per entry above"
"""
text = text[:idx] + new_def

open(MAN, "w").write(text)

import yaml
m = yaml.safe_load(open(MAN))
names = [s["name"] for s in m["skills"]]
print("manifest skills entries:", len(names))
expected = set(json.load(open(os.path.join(tempfile.gettempdir(), "manifest-2d-names.json"))))
print("missing from manifest:", sorted(expected - set(names)))
dupes = sorted({n for n in names if names.count(n) > 1})
print("duplicate entries:", dupes)
print("YAML OK")