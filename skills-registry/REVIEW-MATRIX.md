# Codex / Cline / Hermes Skills Review Matrix

Status: REVIEW PENDING — no skills promoted or installed into any runtime yet.
Generated from live evidence on 2026-12-22. Sources pinned in `manifest.yaml`.

## Runtime discovery paths (verified)

| Runtime | Version | Effective skill locations |
|---|---|---|
| Codex CLI | codex-cli 0.177.1 (`/home/proteu5/.local/bin/codex`) | `~/.codex/skills/.system/` (7 skills, marker file present); `~/.codex/vendor_imports/skills/skills/.curated/` (39 skills, git clone of `github.com/openai/skills` @ `49f948faa9258a0c61caceaf225e179651397431`, blob:none partial). No project-level `.codex/skills` in workspace. Config: `~/.codex/config.toml` |
| Cline | VS Code ext `saoudrizwan.claude-dev` | `~/.agents/skills/` (3 skills, tracked by `.skill-lock.json` v3: cline-sdk, math-olympiad, building-pydantic-ai-agents). No workspace `.cline/skills` or `.agents/skills` |
| Hermes | hermes-agent:v0.22.5-fixed (containers `hermes`, `hermes-dashboard`) | Bundled: `/mnt/Storage/AI/Hermes/data/skills/` (20 categories, curator-managed, `.bundled_manifest`); per-profile mirrors under `/mnt/Storage/AI/Hermes/data/profiles/*/skills/`; project-local: `workspace/365signal-research/skills/`, `workspace/agents/economic-agent/skills/`. NOTE: `/home/proteu5/.hermes` is a stale host-side install — NOT the live state |
| ControlOps project | git `main` @ `8c93b05` | `365signal-research/skills/research/{research-discovery,365signal-research}` (untracked), `agents/economic-agent/skills/idle-research` (untracked) |

Frontmatter validation: 52 SKILL.md scanned; 51 valid YAML frontmatter; **1 defect: `idle-research/SKILL.md` has no YAML frontmatter** (plain markdown headings) — flagged, not fixed (project-owned baseline).

## Review matrix

Classification key: SHARE = share unchanged · ADAPT = adapt for other runtimes (thin wrapper) · SPECIFIC = keep runtime-specific · DEFER = reject/defer (out of scope or blocked)

### Codex system skills (`~/.codex/skills/.system/`)

| Skill | Present in | Classification | Notes |
|---|---|---|---|
| openai-docs | Codex system + curated (contents differ) | SPECIFIC | Codex/ChatGPT Work product knowledge. Duplicate name across the two Codex trees — Codex-internal, not a registry conflict |
| review-agent | Codex | ADAPT | Read-only defect-first code review; generic git workflow. Overlaps Hermes `requesting-code-review` + `codebase-inspection`. Candidate for shared registry |
| skill-creator | Codex | ADAPT | Codex skill authoring guidance; overlaps Hermes `hermes-agent-skill-authoring`. Methodology portable, examples Codex-specific |
| skill-installer | Codex | SPECIFIC | Codex install flow |
| create-statusline | Codex | SPECIFIC | Codex TUI |
| imagegen | Codex | DEFER | OpenAI imagegen dependency |
| match-settings-to-the-task | Codex | DEFER | Codex settings helper |

### Codex curated (`openai/skills` @ 49f948f, 39 skills)

| Skill(s) | Classification | Notes |
|---|---|---|
| **pdf** | **SHARE (priority)** | Document/report generation: reportlab, pdfplumber, pypdf, Poppler rendering. Apache-2.0 (LICENSE.txt). No Cline/Hermes equivalent. Highest-value candidate for ControlOps report writing. Deps: python packages + poppler-utils (verify in hermes container) |
| security-threat-model, security-best-practices, security-ownership-map | ADAPT | Generic security review methodology; valuable for 365signal / MS validation workflows. Check per-skill license files before redistribution |
| playwright, playwright-interactive, screenshot | ADAPT | Browser automation; Hermes container has playwright browsers path env; verify before promoting |
| jupyter-notebook | ADAPT | Generic; low priority |
| gh-address-comments, gh-fix-ci | ADAPT | GitHub workflows; overlaps Hermes bundled `github` category |
| speech, transcribe | DEFER | Audio model dependencies |
| figma ×7, notion ×4, linear, sentry, chatgpt-apps, winui-app, aspnet-core, migrate-to-codex, yeet, hatch-pet, cli-creator, cloudflare-deploy, netlify-deploy, render-deploy, vercel-deploy, define-goal, openai-docs | DEFER | Vendor/SaaS- or platform-specific; out of ControlOps scope; proprietary assets not copied |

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
| `365signal-research/skills/research/research-discovery` | SPECIFIC + thin-wrapper pattern | **Baseline research methodology.** Hermes-specific couplings: `/opt/data/workspace` container paths, 365signal-research profile, Qwen3.8-27B via LM Studio, WP02 driver (`tools/research_catalogue.py`). Execution limits to preserve: ≤10 queries/topic, 5 retrieval attempts/query, citation depth ≤2, ≤50 unique HTTPS URLs, Retrieved-vs-Unverified evidence rules, untrusted-content handling. Portable core = methodology + evidence rules; runtime couplings = paths/profile/model. For Cline/Codex use: thin wrapper SKILL.md that references this file and the same driver, never a duplicated methodology. RAG-MCP compatibility: catalogue output is markdown of URLs; controlops-rag MCP ingest is out of scope of this skill (it explicitly stops before ingestion) — no conflict. Reusability for MS technical validation: high (source selection + provenance rules are domain-neutral) |
| `365signal-research/skills/research/365signal-research` | SPECIFIC | Profile mission/editorial skill; keep in profile scope |
| `agents/economic-agent/skills/idle-research` | SPECIFIC + metadata defect | EconoMist-specific hard limits; **missing YAML frontmatter** — flag to owner; do not promote |

## Duplicates & overlaps detected

1. `openai-docs` — same name in Codex system + curated trees, different content (Codex-internal only).
2. Review functionality: Codex `review-agent` ↔ Hermes `requesting-code-review`/`codebase-inspection` ↔ curated `gh-address-comments`.
3. Skill authoring: Codex `skill-creator` ↔ Hermes `hermes-agent-skill-authoring` ↔ Cline plugin-skill conventions (cline-sdk).
4. Research writing: Hermes `research-paper-writing`/`grounded-citations` ↔ project `research-discovery` ↔ Codex `notion-research-documentation` (deferred, vendor-locked).
5. No name collisions between Cline skills and Hermes bundled categories.

## Recommendations (awaiting review — nothing installed)

Priority order for ControlOps:
1. **pdf** (Apache-2.0) → shared registry → install into Cline + Hermes as read-only reference.
2. **research-discovery** → keep baseline; author thin wrappers for Cline/Codex that invoke the same WP02 driver and preserve all execution limits.
3. **security-threat-model / security-best-practices / security-ownership-map** → adapt for MS validation (license check per skill first).
4. **review-agent** → adapt (strip Codex-only references) as shared review skill.
5. **math-olympiad** → share unchanged (pure reasoning).
6. **building-pydantic-ai-agents** → adapt only if `pydantic_ai` framework adoption is planned.
7. Everything vendor/SaaS-specific → DEFER.

## Rollback

This registry contains no runtime changes. Rollback = `git revert` of the registry commit or delete `workspace/skills-registry/`. No Hermes/Cline/Codex configuration was modified.
