# ControlOps Shared Skills Registry

Version-controlled capability registry for synchronising skills across
**Codex CLI 0.177.1**, **Cline (saoudrizwan.claude-dev)** and **Hermes
(hermes-agent:v0.22.5-fixed)** runtimes.

## Contents

- `REVIEW-MATRIX.md` — Codex/Cline/Hermes skills review matrix (Phase 2 deliverable).
- `manifest.yaml` — machine-readable registry: origins, pinned versions/hashes,
  classifications, dependencies, execution limits.
- `scripts/validate_registry.py` — re-validates frontmatter of every registered
  skill and checks pinned source hashes.
- `scripts/register_codex_skills.py` — Phase 2D: reproducible Codex→Cline
  registration (install / --verify / --rollback). Additive-only, idempotent,
  disabled-first, version-pinned; never touches existing Cline skills or
  `.skill-lock.json`.
- `scripts/set_skill_state.py` — sets Hermes skill enable/disable state through
  the dashboard's own write path (`config_write_scope` → `load_config` →
  `save_disabled_skills` → `save_config`). Run inside the hermes container.
- `VALIDATION-REPORT-2C.md` — Phase 2C installed/discoverable/disabled validation.
- `VALIDATION-REPORT-2D.md` — Phase 2D full-catalogue install validation.
- `inventory-2d.json` — Phase 2D inventory of all 46 Codex-tree skills (frontmatter,
  license presence, sha256 pins, dependency tokens).
- `pre-install-snapshot-2d.json` — sha256 snapshot of `~/.agents` before Phase 2D
  install (additive-only proof input).
- `scripts/install_ms_skills.py` — Phase 3: reproducible microsoft/skills→Cline
  registration (install / --verify / --rollback). Additive-only, idempotent,
  disabled-first, commit-pinned; never overwrites existing skills or
  `.skill-lock.json`.
- `scripts/check_additive_3ms.py` — Phase 3 additive-only proof against
  `pre-install-snapshot-3ms.json`.
- `scripts/apply_manifest_3ms.py` — Phase 3 manifest updater (adds the 205
  MS entries + `sources.microsoft_skills` block; anchor-based, not line-based).
- `VALIDATION-REPORT-3MS.md` — Phase 3 Microsoft skills import validation.
- `inventory-ms.json` — Phase 3 inventory of all 216 MS SKILL.md files.
- `pre-install-snapshot-3ms.json` — sha256 snapshot of `~/.agents` before
  Phase 3 install (additive-only proof input).
- `mcp/mcp-catalog.yaml` — Phase 3B: canonical MCP server catalogue (12
  Microsoft-sourced servers + the 6 protected pre-existing servers; pinned
  versions, auth requirements, per-platform prerequisites).
- `mcp/templates/cline-mcp-settings.linux.json` / `.windows.json` — Phase 3B:
  portable, credential-free Cline MCP configuration templates.
- `scripts/merge_mcp_config.py` — Phase 3B: shared additive-only merge engine
  (backup-first, idempotent, atomic, protected-server guard).
- `scripts/sync_mcp_linux.sh` / `scripts/sync_mcp_windows.ps1` — Phase 3B:
  platform synchronisation wrappers.
- `scripts/smoke_test_mcp.py` — Phase 3B: MCP handshake smoke test
  (initialize + tools/list for enabled servers).
- `MCP-README.md` — Phase 3B: MCP installation, synchronisation and
  prerequisites documentation.
- `VALIDATION-REPORT-MCP.md` — Phase 3B validation results.

## Phase 3B — Cross-platform MCP management (2026-12-22)

The 12 MCP servers from `microsoft/skills/.vscode/mcp.json` are registered in
the live Cline MCP configuration (`~/.cline/data/settings/cline_mcp_settings.json`)
**additively**: the six pre-existing working servers (azure-devops,
microsoft-learn, controlops-graph, github-Local, azure-readonly,
controlops-rag) are protected and verified unchanged. 10 servers enabled,
2 disabled pending prerequisites (`aspire`: CLI not installed; `huggingface`:
requires an HF token). No credentials are committed; `autoApprove: []`
everywhere. Full details, Windows synchronisation instructions and
prerequisites: see `MCP-README.md`.

## Phase 3 — Microsoft skills import (2026-12-22)

All compatible skills from `microsoft/skills` @ `a50fc3f` are installed into
`~/.agents/skills/`, each **installed-but-disabled** and individually
toggleable in the Cline Skills panel. Managed total: **247 skill dirs**
(42 pre-existing + 205 new MS skills; 251 manifest entries).

Deferred / not promoted: `skill-creator` (MS copy skipped — name collision
with the existing Phase 2C Cline skill; additive-only guarantee) and 8 nested
sub-skills (finetuning, deploy-model, capacity, customize, preset,
azure-kubernetes-app-deploy, azure-kubernetes-automatic-readiness,
slack-to-teams — Cline discovery enumerates only one level of
`~/.agents/skills`; they ship verbatim inside their parent skill dirs).

### Verified facts

- **Inventory:** 216 SKILL.md files / 214 unique top-level names
  (`inventory-ms.json`); 205 installed, 1 skipped (collision), 8 nested not
  promoted. Duplicate names resolved plugin-tree-first:
  `applicationinsights-web-ts` (byte-identical) and `entra-agent-id` (plugin
  copy is the v1.1.1 7-file superset → wins).
- **Additive-only proof** (`scripts/check_additive_3ms.py`): all 763 files of
  the pre-install snapshot byte-identical afterwards (0 changed/deleted);
  `.skill-lock.json` unchanged (sha256 verified); 1906 files added; 247 skill
  dirs, 0 missing SKILL.md.
- **Idempotency:** re-running the installer reports `installed this run: 0;
  skipped (already installed): 205`.
- **Disabled state:** 245 of 247 dirs carry `^disabled: true`; the 2 without
  it are `cline-sdk` and `math-olympiad` — pre-existing Phase 2 skills, never
  MS installs (expected).
- **Adapter notes:** `azure-ai-projects-py` ships an `ADAPTER-NOTES.md`
  (upstream SKILL.md references the Codex `apply_patch` tool).
- **Source pin:** `microsoft/skills` @ `a50fc3f32c922763fef923d8ce4623fd5badbf73`;
  MIT LICENSE sha256 pinned in script and manifest; installer aborts on drift.
  Symlinks in the vendor tree are never copied.

### Installation

```
python3 scripts/install_ms_skills.py            # install (additive-only, idempotent)
python3 scripts/install_ms_skills.py --verify   # validate installed state
python3 scripts/install_ms_skills.py --rollback # remove the 205 managed dirs
python3 scripts/check_additive_3ms.py           # additive-only proof
```


## Phase 2C — Cline registration (2026-12-22)

`pdf`, `review-agent`, `skill-creator` and `research-discovery` (thin adapter)
are approved and installed into Cline's global discovery directory
(`~/.agents/skills/`), each **installed-but-disabled**.

### Verified facts (code-level, saoudrizwan.claude-dev 4.1.30)

- Global-skill discovery is a **directory scan** of `~/.agents/skills/` (loader
  `umn.list` in `dist/extension.js`); each subdirectory with a valid
  `SKILL.md` frontmatter (name + description) appears individually in the
  Skills panel.
- Enable/disable persistence is **Cline's own format**: the toggle
  (`toggleSkill` → `OWo` → `gUt`) writes a `disabled: true` key into the
  SKILL.md YAML frontmatter (toggle-managed keys `gRp=["disabled","enabled"]`;
  parser `yLt` reads `disabled ?? (enabled === false)`). Empirical proof:
  `building-pydantic-ai-agents` carries `disabled: true` and is absent from
  the agent's skill list. The registration script writes exactly these bytes —
  no assumed persistence format.
- `~/.agents/.skill-lock.json` is bookkeeping for GitHub-sourced installs only
  and was **not** modified (hash-verified before/after).

### Installation

```
python3 scripts/register_codex_skills.py            # install (additive-only)
python3 scripts/register_codex_skills.py --verify   # validate state
python3 scripts/register_codex_skills.py --rollback # remove the 4 managed dirs
```

Source pins (verified 2026-12-22): curated tree = `openai/skills` @
`49f948faa9258a0c61caceaf225e179651397431`; system tree = codex-cli 0.177.1;
`research-discovery` adapter pins the canonical file by sha256
(`ac8165c0…`). The script aborts if any pin drifts. Codex source trees are
read-only inputs and were never modified.

### Enabling a skill (Cline Skills panel)

Toggle individually in the Cline Skills panel. Before enabling `pdf`, install
its runtime deps on the host: `pip install reportlab pdfplumber pypdf`
(poppler-utils already present). Disabled skills are excluded from the agent's
skill list and cannot be auto-activated.

## Phase 2D — Full compatible catalogue into Cline (2026-12-22)

All 35 remaining compatible skills from the pinned sources are installed into
`~/.agents/skills/`, each **installed-but-disabled** and individually
toggleable in the Cline Skills panel. Managed total: **39** (4 from Phase 2C
+ 35 new). Every skill is independently toggleable; disabling one never affects
the others (Cline's toggle writes only that skill's `disabled: true` frontmatter
key).

Deferred (7, hard Codex-runtime assumptions): `migrate-to-codex`, `openai-docs`
(both trees), `playwright-interactive` (requires the Codex `js_repl` feature),
`hatch-pet`, `create-statusline`, `match-settings-to-the-task`,
`skill-installer`. The latter two also ship no license file.

### Verified facts

- **No upstream drift:** the local curated tree is byte-identical to upstream
  pinned commit `49f948f` (739 files compared via `git hash-object`;
  0 mismatches, 0 missing). The upstream repo README declares deprecation in
  favour of `openai/plugins` — report only; the pinned commit remains the
  source of record.
- **Inventory audit:** 46 Codex-tree skills (`inventory-2d.json`); 0 invalid
  frontmatter; 3 skills lack a license file (2 of them deferred anyway).
- **Idempotency:** re-running the registration script reports every managed
  skill as `skipped (already installed, disabled)`; `--verify` passes.
- **Additive-only proof** (`scripts/check_additive_2d.py`): all 56 files of
  the pre-install snapshot are byte-identical afterwards; `.skill-lock.json`
  unchanged; 707 files added, 0 modified/deleted; 42 skill dirs total.
- **Adapter notes:** 9 skills carrying Codex-runtime references ship an
  `ADAPTER-NOTES.md` in their installed dir (jupyter-notebook, playwright,
  speech, transcribe, imagegen, linear, define-goal, cli-creator, winui-app).
- **Dependency readiness** is recorded per entry in `manifest.yaml` (MCP
  servers, OPENAI_API_KEY, Playwright browsers, vendor CLI auth are user
  actions — not provisioned by this phase).

### Installation

```
python3 scripts/register_codex_skills.py            # install (additive-only, idempotent)
python3 scripts/register_codex_skills.py --verify   # validate state
python3 scripts/register_codex_skills.py --rollback # remove the 39 managed dirs
```

## Phase 2B — Hermes promotion (2026-12-22)

`math-olympiad` and `building-pydantic-ai-agents` are approved and installed
into Hermes as **installed-but-disabled**. Activation is managed exclusively
through the Hermes dashboard (Skills page toggle), which remains the
authoritative surface — no dashboard code was modified.

### Three-state model (recorded per skill in `manifest.yaml`)

| State | Meaning | Where it lives |
|---|---|---|
| **installed** | Skill files present in a profile's skills dir (`skills/shared/`) | `data/profiles/<profile>/skills/shared/<name>/` |
| **enabled** | Skill appears in the agent's prompt snapshot and is invocable | `skills.disabled` list in `data/profiles/<profile>/config.yaml` (absence = enabled) |
| **invocation** | Whether the agent can actually invoke it | Derived: blocked while the name is in the profile's `skills.disabled` list |

### Verified facts (code-level, 2026-12-22)

1. **Activation is per-profile, not global.** `skills.disabled` lives in each
   profile's `config.yaml`; enabling in one profile does not affect the others.
   The dashboard toggle (`PUT /api/skills/toggle`, body `{name, enabled,
   profile}`) writes through `save_disabled_skills` → `save_config`.
2. **Disabled skills cannot be invoked.** `agent.skill_utils.get_disabled_skill_names()`
   (used by the prompt builder's skills snapshot) and
   `tools.skills_tool._is_skill_disabled` both filter disabled names out of
   what the agent sees. Verified: `find_all_skills()` excluded both skills
   while disabled.
3. **`ESSENTIAL_SKILLS = {hermes-agent}`** can never be disabled from any
   surface; neither promoted skill is essential, so both are dashboard-toggleable.
4. **Persistence across restart verified.** After `hermes gateway restart`,
   both skills remained listed as `disabled` and the config lists survived.
5. **No overwrites.** Install was additive: a new `shared` category per
   profile; bundled (`data/skills/`) and existing profile skills untouched.
6. **Limitation:** `hermes skills install` only accepts GitHub/HTTP identifiers
   (no local-path install), so promotion uses an additive file copy — the same
   pattern as the existing local `rag-research` skill.
7. **Limitation:** the active profile `controlops-msft-validator` has the
   `skills` *toolset* disabled (`agent.disabled_toolsets`). Skills are
   surfaced to the agent via the prompt snapshot, not the `skills` tool, so
   enable/disable gating is unaffected; the `skills` tool itself simply isn't
   registered for that profile.

### Enabling a skill (dashboard-managed)

Toggle in the Hermes dashboard Skills page, or via the registry script:

```
docker exec hermes python3 /opt/data/workspace/skills-registry/scripts/set_skill_state.py \
    --profile controlops-msft-validator --enable math-olympiad building-pydantic-ai-agents
```

## Rules

1. **Nothing is installed from this registry until `manifest.yaml` entries with
   `status: pending-review` are approved.** Current status: Phase 2D — all
   compatible entries are `approved-installed-disabled`; no pending-review
   entries remain.
2. Single canonical definition per skill; installation into each runtime is a
   controlled copy, never a move.
3. Hermes bundled and profile-scoped skills are never overwritten.
4. Original source attribution and pinned versions are preserved in
   `manifest.yaml`; proprietary or unlicensed assets are not copied.
5. `research-discovery` methodology stays in its project baseline; other
   runtimes get thin wrappers referencing it, never duplicated methodology.

## Rollback

All registry content is git-tracked in `/mnt/Storage/AI/Hermes/workspace`
(repo root). Rollback = `git revert <commit>` or remove this directory.
No runtime configuration is modified by creating this registry.
