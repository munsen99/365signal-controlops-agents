# Phase 2D Validation Report — Full compatible catalogue into Cline

Date: 2026-12-22 · Scope: expose the complete compatible openai/skills
catalogue in Cline's Skills panel, each skill individually toggleable,
installed disabled-by-default. Extends the Phase 2C baseline (4 managed skills).

## 1. Source integrity (requirement 2: upstream drift)

- Pinned source: `openai/skills` @ `49f948faa9258a0c61caceaf225e179651397431`
  (local mirror: `~/.codex/vendor_imports/skills/skills/.curated/`, blob:none
  partial clone).
- Method: `git ls-tree -r origin/main skills/.curated/` (with `-s` for blob
  hashes; trailing `\n` stripped from paths) → 739 files; each local file
  compared against the upstream blob via `git hash-object`.
- Result: **checked=739, mismatches=0, missing=0** — local tree is byte-identical
  to the pinned commit. No drift.
- Note (report only): the upstream repo README declares the repo deprecated in
  favour of `openai/plugins`. Re-pinning would be a future phase.
- GitHub REST API was rate-limited (HTTP 403) during the phase; all upstream
  comparisons used the local git clone.

## 2. Inventory audit

- `inventory-2d.json`: 46 Codex-tree skills (39 curated + 7 system).
- Frontmatter: **0 invalid** — every SKILL.md has parseable YAML frontmatter
  with `name` + `description`; fm name matches directory in all cases.
- License files: 3 skills lack one — `create-statusline`,
  `match-settings-to-the-task` (both DEFER anyway), `review-agent` (installed
  in Phase 2C; OpenAI-internal, no license shipped). All 35 Phase 2D installs
  have a license file.
- Upstream repo root has no LICENSE file; per-skill license files are the
  attribution of record.

## 3. Classification decisions

| Bucket | Count | Skills |
|---|---|---|
| **Installed (Phase 2D)** | 35 | aspnet-core, chatgpt-apps, cli-creator, cloudflare-deploy, define-goal, deploy*, figma ×8, gh-address-comments, gh-fix-ci, imagegen, jupyter-notebook, linear, netlify-deploy, notion ×4, playwright, render-deploy, screenshot, sentry, speech, transcribe, vercel-deploy, winui-app, yeet (+ security-threat-model, security-best-practices, security-ownership-map) |
| Already installed (2C) | 4 | pdf, review-agent, skill-creator, research-discovery (adapter) |
| **Deferred** | 7 | migrate-to-codex, openai-docs (both trees), playwright-interactive, hatch-pet, create-statusline, match-settings-to-the-task, skill-installer |

Deferral rationale: hard Codex-runtime assumptions (`CODEX_HOME`, `CODEX_*` env,
built-in `image_gen`/`js_repl` tools, Codex TUI/config) or no Cline-side
equivalent. `create-statusline` and `match-settings-to-the-task` also ship no
license file.

## 4. Install validation

- First run: **35 installed (disabled), 4 skipped (2C-managed), 0 failures**;
  built-in `--verify` → **verification PASSED** (pins re-checked, frontmatter
  parsed, `disabled: true` present, protected skills intact).
- Idempotency rerun: **39 skipped, 0 installed, 0 failures**; verify PASSED.
- Standalone `--verify`: PASSED.
- `install_copy` is idempotent by design: an existing destination is accepted
  only if its SKILL.md carries the `disabled: true` flag; anything else raises
  for manual inspection.

## 5. Additive-only proof (requirement: never touch existing state)

`scripts/check_additive_2d.py` against `pre-install-snapshot-2d.json`:

- Snapshot entries: 56 → **changed/deleted: 0**.
- `.skill-lock.json`: **unchanged** (sha256 verified).
- Files added: 707 (35 new skill dirs incl. ADAPTER-NOTES.md ×9).
- Skill dirs under `~/.agents/skills/`: 42 = 3 pre-existing lock-tracked
  (cline-sdk, math-olympiad, building-pydantic-ai-agents) + 39 managed.
- No Hermes/Cline configuration, MCP config, profiles, Docker mounts or
  credentials were modified.

## 6. Toggle mechanics (unchanged from 2C, re-verified)

Cline's Skills-panel toggle (`toggleSkill` → `OWo` → `gUt` in
`dist/extension.js`) writes exactly the `disabled: true` SKILL.md frontmatter
key this phase installs; parser `yLt` reads `disabled ?? (enabled === false)`.
Each of the 39 managed skills therefore appears individually in the panel and
toggles independently. Disabled skills are excluded from the agent's skill list.

## 7. Dependency readiness (recorded per entry in manifest.yaml)

- MCP-dependent (figma ×8, notion ×4, linear, sentry): not-ready until the
  corresponding MCP server is configured in Cline (user action).
- API-key-dependent (speech, transcribe, imagegen): require OPENAI_API_KEY
  (absent on this host; not provisioned by this phase).
- Provider-dependent (playwright): `npx playwright install chromium` at first use.
- Platform-limited (winui-app): Windows host required to build/run.
- Auth-dependent (gh-address-comments, gh-fix-ci, *-deploy): vendor CLI auth at use time.
- Everything else: ready (runtime-agnostic guidance/scripts).

## 8. Rollback

`python3 scripts/register_codex_skills.py --rollback` removes exactly the 39
managed directories; pre-existing Cline skills and `.skill-lock.json` are never
touched. Registry content rollback = `git revert` of the Phase 2D commit.