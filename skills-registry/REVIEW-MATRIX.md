# Codex / Cline / Hermes Skills Review Matrix

Status: PHASE 2D — the complete compatible openai/skills catalogue is exposed in Cline's Skills panel: 39 managed skills (Phase 2C: pdf, review-agent, skill-creator, research-discovery thin adapter; Phase 2D: +35 from openai/skills@49f948f curated + codex-cli 0.177.1 system trees), each installed-but-disabled and individually toggleable via the Cline Skills panel (persistence format is Cline's own `disabled: true` SKILL.md frontmatter, verified in the saoudrizwan.claude-dev 4.1.30 bundle). Phase 2B: math-olympiad + building-pydantic-ai-agents installed into Hermes (dashboard-managed). 7 skills deferred with reasons (bottom of file).
Generated from live evidence on 2026-12-22. Sources pinned in `manifest.yaml`.

## Runtime discovery paths (verified)

| Runtime | Version | Effective skill locations |
|---|---|---|
| Codex CLI | codex-cli 0.177.1 (`/home/proteu5/.local/bin/codex`) | `~/.codex/skills/.system/` (7 skills, marker file present); `~/.codex/vendor_imports/skills/skills/.curated/` (39 skills, git clone of `github.com/openai/skills` @ `49f948faa9258a0c61caceaf225e179651397431`, blob:none partial). No project-level `.codex/skills` in workspace. Config: `~/.codex/config.toml` |
| Cline | VS Code ext `saoudrizwan.claude-dev` | `~/.agents/skills/` (42 skill dirs: 3 lock-tracked by `.skill-lock.json` v3 — cline-sdk, math-olympiad, building-pydantic-ai-agents — plus 39 registry-managed, all installed disabled; the lock file is GitHub-sourced-install bookkeeping only and was NOT modified, hash-verified). No workspace `.cline/skills` or `.agents/skills` |
| Hermes | hermes-agent:v0.22.5-fixed (containers `hermes`, `hermes-dashboard`) | Bundled: `/mnt/Storage/AI/Hermes/data/skills/` (20 categories, curator-managed, `.bundled_manifest`); per-profile mirrors under `/mnt/Storage/AI/Hermes/data/profiles/*/skills/`; project-local: `workspace/365signal-research/skills/`, `workspace/agents/economic-agent/skills/`. NOTE: `/home/proteu5/.hermes` is a stale host-side install — NOT the live state |
| ControlOps project | git `main` @ `8c93b05` | `365signal-research/skills/research/{research-discovery,365signal-research}` (untracked), `agents/economic-agent/skills/idle-research` (untracked) |

Frontmatter validation: 52 SKILL.md scanned in the 2C sweep; 51 valid YAML frontmatter; **1 defect: `idle-research/SKILL.md` has no YAML frontmatter** (plain markdown headings) — flagged, not fixed (project-owned baseline). Phase 2D inventory: 46 Codex-tree skills scanned; **0 invalid frontmatter** (name + description keys present; fm name matches directory in all cases).

## Review matrix

Classification key: SHARE = share unchanged · ADAPT = adapt for other runtimes (thin wrapper) · SPECIFIC = keep runtime-specific · DEFER = reject/defer (out of scope or blocked)

### Codex system skills (`~/.codex/skills/.system/`)

| Skill | Present in | Classification | Notes |
|---|---|---|---|
| openai-docs | Codex system + curated (contents differ) | SPECIFIC | Codex/ChatGPT Work product knowledge. Duplicate name across the two Codex trees — Codex-internal, not a registry conflict |
| review-agent | Codex | ADAPT | Read-only defect-first code review; generic git workflow. Overlaps Hermes `requesting-code-review` + `codebase-inspection`. Candidate for shared registry. **Phase 2C: INSTALLED into Cline (disabled).** SKILL.md body verified runtime-neutral (no Codex-specific references) |
| skill-creator | Codex | ADAPT | Codex skill authoring guidance; overlaps Hermes `hermes-agent-skill-authoring`. Methodology portable, examples Codex-specific. **Phase 2C: INSTALLED into Cline (disabled).** Apache-2.0 license.txt bundled |
| skill-installer | Codex | SPECIFIC | Codex install flow |
| create-statusline | Codex | SPECIFIC | Codex TUI |
| imagegen | Codex | ADAPT | **Phase 2D: INSTALLED into Cline (disabled).** The Codex built-in `image_gen` tool does not exist in Cline; the documented CLI fallback requires OPENAI_API_KEY (absent on this host). ADAPTER-NOTES.md shipped in the installed dir |
| match-settings-to-the-task | Codex | DEFER | Codex settings helper |

### Codex curated (`openai/skills` @ 49f948f, 39 skills)

| Skill(s) | Classification | Notes |
|---|---|---|
| **pdf** | **SHARE (priority)** | Document/report generation: reportlab, pdfplumber, pypdf, Poppler rendering. Apache-2.0 (LICENSE.txt). No Cline/Hermes equivalent. Highest-value candidate for ControlOps report writing. **Phase 2C: INSTALLED into Cline (disabled).** Deps: python packages + poppler-utils (host has poppler; reportlab/pdfplumber/pypdf must be pip-installed before enabling) |
| security-threat-model, security-best-practices, security-ownership-map | ADAPT | Generic security review methodology; valuable for 365signal / MS validation workflows. **Licenses verified Apache-2.0 (2026-12-22). Phase 2D: INSTALLED into Cline (disabled).** MS-validation adaptation remains a future enhancement |
| playwright, screenshot | ADAPT | **Phase 2D: INSTALLED into Cline (disabled).** playwright needs `npx playwright install chromium` at first use; screenshot has Linux fallbacks (scrot → gnome-screenshot → ImageMagick `import`; `--app/--window-name/--list-windows` flags are macOS-only). playwright-interactive DEFERRED (requires Codex `js_repl` feature) |
| jupyter-notebook | ADAPT | **Phase 2D: INSTALLED into Cline (disabled).** Scripts runtime-agnostic (python3 + jupyter/nbformat via uv or pip); `$CODEX_HOME` path refs mapped in ADAPTER-NOTES.md |
| gh-address-comments, gh-fix-ci | ADAPT | **Phase 2D: INSTALLED into Cline (disabled).** Requires authenticated `gh` CLI at use time; overlaps Hermes bundled `github` category |
| speech, transcribe | ADAPT | **Phase 2D: INSTALLED into Cline (disabled).** Require OPENAI_API_KEY at runtime (absent on this host; not provisioned by this phase) |
| figma ×8, notion ×4, linear, sentry, chatgpt-apps, winui-app, aspnet-core, yeet, cli-creator, cloudflare-deploy, netlify-deploy, render-deploy, vercel-deploy, define-goal | ADAPT | **Phase 2D: INSTALLED into Cline (disabled).** Vendor/SaaS skills become usable once their MCP server/CLI auth is configured (dependency-readiness recorded per entry in manifest.yaml). Proprietary assets not copied beyond the skill dirs themselves |
| migrate-to-codex, openai-docs, hatch-pet, create-statusline, match-settings-to-the-task, skill-installer, playwright-interactive | DEFER | Hard Codex-runtime assumptions (CODEX_HOME / codex config / js_repl / TUI) or no Cline-side equivalent; create-statusline & match-settings-to-the-task also ship no license file |

### Cline skills (`~/.agents/skills/`)

| Skill | Present in | Classification | Notes |
|---|---|---|---|
| cline-sdk | Cline | SPECIFIC | @cline/sdk runtime knowledge; runtime-specific by definition |
| math-olympiad | Cline | SHARE | Pure reasoning, no tools; portable to any runtime. Pinned hash `0fab8dec…` in `.skill-lock.json` |
| building-pydantic-ai-agents | Cline | ADAPT | MIT licensed; Pydantic AI framework guidance. Workspace uses `pydantic` models (aea) — confirm whether `pydantic_ai` framework itself is used before promoting. Pinned hash `b6d0d60f…` |

### Hermes bundled (`/mnt/Storage/AI/Hermes/data/skills/`)

| Category highlights | Classification | Notes |
|---|---|---|
| research: grounded-citations, research-paper-writing, arxiv, llm-wiki, blogwatcher, competitor-news-monitor, polymarket | SPECIFIC | Curator-managed bundled content; do not overwrite. `grounded-citations`/`research-paper-writing` overlap functionally with Codex `notion-research-documentation` (deferred) and project `research-discovery` |
| software-development: test-driven-development, systematic-debugging, codebase-inspection, requesting-code-review, simplify-code, spike, plan | SPECIFIC | Overlap with Codex `review-agent` noted; Hermes copies stay untouched |
| All other categories | SPECIFIC | Bundled manifest-managed |

### ControlOps project skills (baseline — treat as-is)

| Skill | Classification | Assessment |
|---|---|---|
| `365signal-research/skills/research/research-discovery` | SPECIFIC + thin-wrapper pattern | **Baseline research methodology.** Hermes-specific couplings: `/opt/data/workspace` container paths, 365signal-research profile, Qwen3.8-27B via LM Studio, WP02 driver (`tools/research_catalogue.py`). Execution limits to preserve: ≤10 queries/topic, 5 retrieval attempts/query, citation depth ≤2, ≤50 unique HTTPS URLs, Retrieved-vs-Unverified evidence rules, untrusted-content handling. Portable core = methodology + evidence rules; runtime couplings = paths/profile/model. For Cline/Codex use: thin wrapper SKILL.md that references this file and the same driver, never a duplicated methodology. **Phase 2C: thin Cline adapter installed at `~/.agents/skills/research-discovery/` (disabled)** — references the canonical file by absolute path + sha256 pin, restates all execution limits as binding, maps container→host paths; canonical file untouched. RAG-MCP compatibility: catalogue output is markdown of URLs; controlops-rag MCP ingest is out of scope of this skill (it explicitly stops before ingestion) — no conflict. Reusability for MS technical validation: high (source selection + provenance rules are domain-neutral) |
| `365signal-research/skills/research/365signal-research` | SPECIFIC | Profile mission/editorial skill; keep in profile scope |
| `agents/economic-agent/skills/idle-research` | SPECIFIC + metadata defect | EconoMist-specific hard limits; **missing YAML frontmatter** — flag to owner; do not promote |

## Duplicates & overlaps detected

1. `openai-docs` — same name in Codex system + curated trees, different content (Codex-internal only).
2. Review functionality: Codex `review-agent` ↔ Hermes `requesting-code-review`/`codebase-inspection` ↔ curated `gh-address-comments`.
3. Skill authoring: Codex `skill-creator` ↔ Hermes `hermes-agent-skill-authoring` ↔ Cline plugin-skill conventions (cline-sdk).
4. Research writing: Hermes `research-paper-writing`/`grounded-citations` ↔ project `research-discovery` ↔ Codex `notion-research-documentation` (deferred, vendor-locked).
5. No name collisions between Cline skills and Hermes bundled categories.

## Recommendations (Phase 2D status)

Priority order for ControlOps:
1. **pdf** (Apache-2.0) → **DONE (Phase 2C): installed into Cline, disabled.** Enable via Skills panel after `pip install reportlab pdfplumber pypdf` on the host.
2. **research-discovery** → **DONE (Phase 2C): thin Cline adapter installed (disabled).** Baseline remains canonical; wrapper references it, never duplicates it.
3. **security-threat-model / security-best-practices / security-ownership-map** → **DONE (Phase 2D): installed into Cline, disabled.** MS-validation adaptation remains a future enhancement.
4. **review-agent** → **DONE (Phase 2C): installed into Cline, disabled.** SKILL.md verified runtime-neutral; no Codex-specific references found.
5. **skill-creator** → **DONE (Phase 2C): installed into Cline, disabled.** Apache-2.0 license.txt bundled; examples are Codex-flavoured (methodology portable).
6. **math-olympiad** → Phase 2B: installed into Hermes (dashboard-managed).
7. **building-pydantic-ai-agents** → Phase 2B: installed into Hermes (dashboard-managed, currently disabled).
8. Vendor/SaaS- and platform-specific skills → **Phase 2D: installed disabled with per-entry dependency-readiness recorded** (MCP servers / API keys / vendor CLI auth are user actions, not provisioned by this phase). Only the 7 hard-runtime-assumption skills remain DEFER (see deferred section of manifest.yaml).

## Rollback

Phase 2D runtime changes are confined to 39 managed directories under
`~/.agents/skills/` (4 from Phase 2C + 35 new), each installed disabled.
Rollback: `python3 scripts/register_codex_skills.py --rollback` (removes exactly
the managed directories; existing Cline skills and `.skill-lock.json` are never
touched — hash-verified before/after via `scripts/check_additive_2d.py`).
Registry content rollback = `git revert` of the Phase 2D commit or delete
`workspace/skills-registry/`. No Hermes/Cline configuration, MCP config,
profiles, Docker mounts or credentials were modified.
