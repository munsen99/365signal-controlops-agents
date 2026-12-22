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
- `scripts/set_skill_state.py` — sets Hermes skill enable/disable state through
  the dashboard's own write path (`config_write_scope` → `load_config` →
  `save_disabled_skills` → `save_config`). Run inside the hermes container.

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
