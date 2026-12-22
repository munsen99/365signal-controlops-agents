# VALIDATION-REPORT-MCP.md — Phase 3B: Cross-platform MCP management

Date: 2026-12-22 · Host: Linux (proteu5) · Cline: saoudrizwan.claude-dev 4.1.30

## Upstream reference

* `microsoft/skills/.vscode/mcp.json` @ commit
  `a50fc3f32c922763fef923d8ce4623fd5badbf73`
* File sha256: `99ac547cb697e67d104d17375642f7a8f73cd34f2444d27eada8196d68cda926`
* Upstream lists 14 servers; 12 were imported as requested. `github`
  (GitHub Copilot MCP) and `microsoft-docs` were intentionally NOT added —
  they duplicate the existing working `github-Local` and `microsoft-learn`
  servers.

## 1. Existing MCP servers preserved

Pre-merge snapshot: `/tmp/pre-merge-mcp-3b.json`
(sha256 `a470cf036eae99ee9bb6831935b344d00e6214a79a9ad91b2b1c491723afae30`).

| Check | Result |
|---|---|
| Protected servers changed | **NONE** |
| Protected servers missing | **NONE** |
| Servers removed | **NONE** |
| Total servers after merge | 18 (6 protected + 12 new) |

The merge engine hard-aborts if a template contains a protected name and
verifies protected entries are deep-equal to their pre-merge state after
every run. Backups: `~/.cline/backups/cline_mcp_settings.<UTC>.json`
(outside Git).

## 2. New servers registered (12)

Added in one run: ESLint, aspire, chrome-devtools, context7, deepwiki,
huggingface, markitdown, memory, playwright, sequentialthinking, svelte,
terraform. Idempotency re-run: `added=0 preserved=12 total=18`.

Enabled: 10 · Disabled (policy): 2 — `aspire` (CLI not installed),
`huggingface` (requires HF token). `autoApprove: []` on every entry.

## 3. Smoke tests (final full run, --headless)

| Server | Result | Detail |
|---|---|---|
| ESLint | OK | serverInfo=ESLint, 1 tool |
| azure-devops (protected) | OK | 28 tools |
| azure-readonly (protected) | OK | 71 tools |
| chrome-devtools | OK | 38 tools |
| context7 | OK | 2 tools |
| controlops-graph (protected) | OK | 3 tools |
| controlops-rag (protected) | OK | 5 tools |
| deepwiki | OK | HTTP 200, initialize response |
| github-Local (protected) | OK | 22 tools |
| markitdown | OK | 1 tool |
| memory | OK | 9 tools |
| microsoft-learn (protected) | OK | HTTP 200, initialize response |
| playwright | OK | 25 tools |
| sequentialthinking | OK | 1 tool |
| svelte | OK | HTTP 200, initialize response |
| terraform | OK | 9 tools |
| aspire | SKIPPED | disabled (prerequisite: `dotnet tool install -g aspire.cli`) |
| huggingface | SKIPPED | disabled (prerequisite: HF token) |

Summary: **OK=16 WARN=0 FAIL=0 SKIPPED=2**.

## 4. Upstream drift found and adapted

* **deepwiki**: upstream SSE endpoint `https://mcp.deepwiki.com/sse` now
  returns HTTP 410 Gone (GET) / 405 (POST). DeepWiki MCP Server 4.0.2
  serves streamable HTTP at `https://mcp.deepwiki.com/mcp` — templates and
  catalogue adapted and verified (initialize OK).
* **markitdown**: `markitdown-mcp==0.0.1a9` depends on
  `markitdown[all]>=0.1.10` → `azure-ai-contentunderstanding>=1.2.0b3`
  (pre-release). uvx refuses pre-releases by default; invocation requires
  `uvx --prerelease=allow`. Encoded in both templates + catalogue.

## 5. Secrets

Automated scan of all 9 committed framework files (6 secret patterns incl.
`ghp_`, `github_pat_`, `sk-`, Bearer tokens, private keys): **0 hits**.
The live Cline config (contains `GITHUB_PERSONAL_ACCESS_TOKEN` locally) is
never staged. Memory-server data lives outside Git
(`~/.local/share/controlops/mcp-memory/`).

## 6. Outstanding requirements

| Item | Needed to enable |
|---|---|
| aspire | `dotnet tool install -g aspire.cli` (17.0.2), then flip `disabled:false` |
| huggingface | HF API token → replace `__HF_TOKEN__` in the LIVE config only, then `disabled:false` |
| context7 (optional) | `CONTEXT7_API_KEY` for higher rate limits (local only) |