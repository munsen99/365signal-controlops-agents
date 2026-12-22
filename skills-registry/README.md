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
