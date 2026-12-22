# Phase 2C Validation Report — Codex skills registered in Cline

Date: 2026-12-22. Scope: Cline (saoudrizwan.claude-dev 4.1.30) global skill
discovery directory `~/.agents/skills/`. No Hermes profiles, MCP configs,
Infisical, Docker mounts or credentials were touched.

## 1. Inventory cross-reference

46 Codex skills discovered (39 curated `~/.codex/vendor_imports/skills/skills/.curated`
+ 7 system `~/.codex/skills/.system`: create-statusline, imagegen,
match-settings-to-the-task, openai-docs, review-agent, skill-creator,
skill-installer). All cross-referenced against `manifest.yaml` and `REVIEW-MATRIX.md`. Result:
4 approved for Cline registration (pdf, review-agent, skill-creator,
research-discovery); everything else remains deferred/pending with reasons in
`manifest.yaml` (`deferred:` section) and `REVIEW-MATRIX.md`.

## 2. Installed / discoverable / disabled

| Skill | Installed | Discoverable (panel) | Disabled (initial) | Frontmatter valid | Supporting files |
|---|---|---|---|---|---|
| pdf | `~/.agents/skills/pdf/` (4 files) | yes (dir scan) | yes — `disabled: true` | yes (yaml OK, name+description) | LICENSE.txt, agents/, assets/ byte-identical to source |
| review-agent | `~/.agents/skills/review-agent/` (2 files) | yes | yes — `disabled: true` | yes | agents/openai.yaml byte-identical |
| skill-creator | `~/.agents/skills/skill-creator/` (9 files) | yes | yes — `disabled: true` | yes | license.txt, agents/, assets/, references/, scripts/ byte-identical |
| research-discovery | `~/.agents/skills/research-discovery/` (1 file, thin adapter by design) | yes | yes — `disabled: true` | yes | references canonical by absolute path + sha256 pin |

Discovery mechanism (verified in extension bundle `dist/extension.js`):
global skills are loaded by directory scan of `~/.agents/skills/` (loader
`umn.list`); each directory with valid SKILL.md frontmatter appears individually
in the Skills panel. `.skill-lock.json` is bookkeeping for GitHub-sourced
installs only and was NOT modified (sha256 verified before/after install).

Disabled mechanism (Cline's own persistence format, not assumed): the panel
toggle (`toggleSkill` → `OWo` → `gUt`) writes `disabled: true` into the
SKILL.md YAML frontmatter; parser `yLt` reads `disabled ?? (enabled === false)`;
toggle-managed keys `gRp=["disabled","enabled"]`. Empirical proof the format
gates activation: pre-existing `building-pydantic-ai-agents` carries
`disabled: true` and is absent from the agent's skill list. The registration
script writes exactly these bytes.

## 3. Independent enable/disable

Each skill is an independent directory with its own frontmatter; toggling one in
the Skills panel rewrites only that file's `disabled` key. No cross-dependencies
between the four installs. Existing Cline skills (cline-sdk, math-olympiad,
building-pydantic-ai-agents) hash-verified unchanged (`sha256sum -c` OK).

## 4. Disabled skills are not auto-activated

All four carry `disabled: true`; Cline's parser excludes them from the agent's
skill list (same code path that excludes building-pydantic-ai-agents). They
cannot be invoked until the user toggles them in the Skills panel.

## 5. Runtime dependencies

- pdf: host python3 lacks `reportlab`, `pdfplumber`, `pypdf` (poppler-utils
  present: pdftoppm/pdftotext). Action required before enabling:
  `pip install reportlab pdfplumber pypdf`. Recorded in manifest.
- review-agent, skill-creator: no runtime dependencies (prompt-only skills).
- research-discovery adapter: requires the canonical file and driver at the
  pinned absolute paths (both verified present; canonical sha256
  `ac8165c0…` recorded in the adapter frontmatter).

## 6. Source integrity

Codex source trees untouched (hashes match pins; script aborts on drift).
Vendor tree pinned at `openai/skills @ 49f948faa9258a0c61caceaf225e179651397431`;
system tree at codex-cli 0.177.1. Licences checked: pdf Apache-2.0 (LICENSE.txt),
skill-creator Apache-2.0 (license.txt), review-agent internal/OpenAI (no
license file shipped), security trio Apache-2.0 (verified; deferred for ADAPT
work, not licence). No name collisions: none of the four names existed in
`~/.agents/skills/` before installation (additive-only install enforced by
FileExistsError guard).

## 7. Rollback

`python3 scripts/register_codex_skills.py --rollback` removes exactly the four
managed directories. Existing Cline skills and `.skill-lock.json` are never
touched by install, verify or rollback.

## 8. Post-activation test (user action)

Toggle one skill (suggest `review-agent`, dependency-free) in the Cline Skills
panel, confirm it appears in the agent's skill list, invoke it on a small diff,
then toggle it back off. Repeat for the others at the user's discretion. Do not
enable all four simultaneously.