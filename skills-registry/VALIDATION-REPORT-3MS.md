# Phase 3 Validation Report — Microsoft skills import into Cline

Date: 2026-12-22 · Scope: import all skills from `microsoft/skills` into
Cline's global discovery directory (`~/.agents/skills/`), each
installed-but-disabled and individually toggleable. Extends the Phase 2D
baseline (42 skill dirs → 247).

## 1. Source integrity

- Pinned source: `microsoft/skills` @
  `a50fc3f32c922763fef923d8ce4623fd5badbf73` (local mirror:
  `~/.codex/vendor_imports/skills-microsoft`).
- License: MIT; repo LICENSE sha256 pinned in both
  `scripts/install_ms_skills.py` and `manifest.yaml`
  (`d9a1b1e30d633d5732ea18e3cba9538d293ebc53e1a9e4e96ab739e0c5c4f1cb`).
  The installer aborts if the pin drifts.
- Symlinks in the vendor tree are never copied (resolved content only).

## 2. Inventory audit

- `inventory-ms.json`: **216 SKILL.md files / 214 unique top-level names**.
  Plugin-tree distribution: azure-sdk-python 40, azure-skills 35,
  azure-sdk-dotnet 29, azure-sdk-java 26, azure-sdk-typescript 25,
  `.github/skills` 13, deep-wiki 10, azure-sdk-rust 8, aks-skills 6,
  microsoft-365-agents-toolkit 6, azure-cost 4, azure-observability 4,
  azure-advisor 3, azure-kusto-graph-skills 3, azure-local-skills 2,
  azure-support 1, foundry-iq-skills 1.
- Every installed SKILL.md parses as YAML frontmatter with `name` +
  `description` (installer `--verify` enforces this per skill).

## 3. Classification decisions

| Bucket | Count | Detail |
|---|---|---|
| **Installed (Phase 3)** | **205** | unique top-level names; each installed verbatim + `disabled: true` injected as the last frontmatter key (line-based, before the closing `---`) |
| Skipped (collision) | 1 | `skill-creator` — MS copy skipped; name collision with the existing Phase 2C Cline `skill-creator` (additive-only guarantee: never overwrite). MS copy remains in the vendor clone. |
| Nested sub-skills not promoted | 8 | finetuning, deploy-model, capacity, customize, preset, azure-kubernetes-app-deploy, azure-kubernetes-automatic-readiness, slack-to-teams — Cline discovery enumerates only one level of `~/.agents/skills`; they ship verbatim as content inside their parent skill dirs. |
| Duplicate names resolved | 2 | `applicationinsights-web-ts` (plugin copy byte-identical); `entra-agent-id` (plugin copy is the v1.1.1 7-file superset → plugin tree wins). Policy: **plugin tree wins duplicates**. |

- `ADAPTER-NOTES.md` added for `azure-ai-projects-py` (Codex `apply_patch`
  reference in the upstream SKILL.md).

## 4. Install validation

- First run: **205 installed (disabled), 0 skipped, 0 failures**; internal
  verification **PASSED** (pins re-checked, frontmatter parsed,
  `disabled: true` present, protected skills intact).
- Idempotency rerun: **installed this run: 0; skipped (already installed):
  205**.
- `--verify` mode validates installed state only; `--rollback` removes
  exactly the 205 managed directories.
- `grep -rl '^disabled: true' ~/.agents/skills/*/SKILL.md` → 245 of 247;
  the 2 without the flag are `cline-sdk` and `math-olympiad` — **pre-existing
  Phase 2 skills, not MS installs** (expected; they were never disabled by
  policy). All 205 MS-installed skills carry the flag.

## 5. Additive-only proof (never touch existing state)

`scripts/check_additive_3ms.py` against `pre-install-snapshot-3ms.json`:

- Snapshot entries: 763 → **changed/deleted: 0**.
- `.skill-lock.json`: **unchanged** (sha256
  `7bfb86541eeb5a5ebcc26bde47de64aaecf53ae6727754c2c7a3a8d0bf330813`).
- Files added: 1906 (205 new skill dirs + ADAPTER-NOTES.md).
- Skill dirs under `~/.agents/skills/`: 42 → **247**; 0 missing SKILL.md.
- No Hermes/Cline configuration, MCP config, profiles, Docker mounts or
  credentials were modified.

## 6. Toggle mechanics (unchanged from 2C/2D)

Cline's Skills-panel toggle (`toggleSkill` → `OWo` → `gUt` in
`dist/extension.js`) writes exactly the `disabled: true` SKILL.md frontmatter
key this phase installs; parser `yLt` reads `disabled ?? (enabled === false)`.
Each of the 205 MS skills therefore appears individually in the panel and
toggles independently. Disabled skills are excluded from the agent's skill list.

## 7. Registry bookkeeping

- `manifest.yaml`: skills entries **46 → 251 (+205)**; every MS entry carries
  `origin: microsoft_skills(microsoft/skills@a50fc3f)`, `license`,
  `status: approved-installed-disabled`, and a `cline:` block with
  `installed/enabled/invocation/source_pin/dependency_readiness`.
- `sources.microsoft_skills` block added (repo, commit, local path, license
  sha256, inventory note).
- 2 Phase 3 deferral notes appended to the `deferred:` list (11 total).
- `yaml.safe_load` OK after edit; all 205 MS entries validated.

## 8. Rollback

`python3 scripts/install_ms_skills.py --rollback` removes exactly the 205
managed directories; pre-existing Cline skills (incl. the 3 lock-tracked ones
and the Phase 2D installs) and `.skill-lock.json` are never touched. Registry
content rollback = `git revert` of the Phase 3 commit.