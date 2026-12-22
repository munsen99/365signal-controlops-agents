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
- `scripts/register_codex_skills.py` — Phase 2C: reproducible Codex→Cline
  registration (install / --verify / --rollback). Additive-only, disabled-first,
  version-pinned; never touches existing Cline skills or `.skill-lock.json`.
- `scripts/set_skill_state.py` — sets Hermes skill enable/disable state through
  the dashboard's own write path (`config_write_scope` → `load_config` →
  `save_disabled_skills` → `save_config`). Run inside the hermes container.
- `VALIDATION-REPORT-2C.md` — Phase 2C installed/discoverable/disabled validation.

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
   `status: pending-review` are approved.** Current status: review pending.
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
