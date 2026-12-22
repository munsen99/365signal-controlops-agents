# MCP Server Management & Cross-Platform Synchronisation

Phase 3B of the ControlOps skills framework: a canonical, Git-managed MCP
server catalogue plus additive synchronisation scripts for **Linux** and
**Windows**. Upstream reference:
`microsoft/skills/.vscode/mcp.json` (pinned read 2026-12-22, commit
`a50fc3f32c922763fef923d8ce4623fd5badbf73`).

## Files

| File | Purpose |
|---|---|
| `mcp/mcp-catalog.yaml` | Canonical catalogue: 12 Microsoft-sourced servers + the 6 protected pre-existing servers, pinned versions, auth requirements, per-platform prerequisites. |
| `mcp/templates/cline-mcp-settings.linux.json` | Credential-free Cline MCP template (Linux). |
| `mcp/templates/cline-mcp-settings.windows.json` | Credential-free Cline MCP template (Windows). |
| `scripts/merge_mcp_config.py` | Shared merge engine (additive-only, backup-first, idempotent, atomic). |
| `scripts/sync_mcp_linux.sh` | Linux synchronisation wrapper. |
| `scripts/sync_mcp_windows.ps1` | Windows PowerShell synchronisation wrapper. |
| `scripts/smoke_test_mcp.py` | Handshake smoke test for enabled servers. |

## Quick start

**Linux**
```bash
cd <repo>/workspace/skills-registry
scripts/sync_mcp_linux.sh            # merge into ~/.cline/data/settings/cline_mcp_settings.json
scripts/sync_mcp_linux.sh --dry-run # preview
python3 scripts/smoke_test_mcp.py --headless
```

**Windows (PowerShell)**
```powershell
cd <repo>\workspace\skills-registry
.\scripts\sync_mcp_windows.ps1           # merge into %USERPROFILE%\.cline\data\settings\cline_mcp_settings.json
.\scripts\sync_mcp_windows.ps1 -DryRun  # preview
python .\scripts\smoke_test_mcp.py --headless
```
If script execution is blocked:
`powershell -ExecutionPolicy Bypass -File .\scripts\sync_mcp_windows.ps1`

## Synchronisation semantics (both platforms)

* **Additive-only** — servers already present in the live config are never
  modified or removed. This protects local credentials and tuned settings.
* **Protected** — the six pre-existing working servers (`azure-devops`,
  `microsoft-learn`, `controlops-graph`, `github-Local`, `azure-readonly`,
  `controlops-rag`) are hard-coded in the merge engine; it aborts if a
  template ever contains one, and verifies they are unchanged after merging.
* **Backup first** — every merge copies the live config to
  `~/.cline/backups/cline_mcp_settings.<UTC timestamp>.json` (outside Git).
* **Idempotent** — re-running adds 0 servers and changes nothing else.
* **Atomic** — the live file is replaced via temp file + `os.replace`.

### Updating a pinned version later

The merge never overwrites existing entries. To apply a new pinned version
from the template: delete that server's entry from the live config (Cline MCP
panel or editor), then re-run the sync script. Local credential-bearing
entries should be updated in place by hand and must never be committed.

## Server catalogue (12 imported)

| Server | Transport | Pinned | Auth | Status | Prerequisites |
|---|---|---|---|---|---|
| aspire | stdio | aspire.cli 17.0.2 (dotnet) | no | **disabled** | `dotnet tool install -g aspire.cli` |
| chrome-devtools | stdio | chrome-devtools-mcp 1.17.0 | no | enabled | Google Chrome |
| context7 | stdio | @upstash/context7-mcp 4.9.17 | no | enabled | none (optional API key for rate limits) |
| deepwiki | streamableHttp | DeepWiki 4.0.2 remote | no | enabled | none |
| ESLint | stdio | eslint 10.17.0 | no | enabled | none (useful with a flat config) |
| huggingface | streamableHttp | remote | **yes** | **disabled** | HF token → replace `__HF_TOKEN__` locally |
| markitdown | stdio | markitdown-mcp 0.0.1a9 | no | enabled | uv/uvx; **needs `--prerelease=allow`** |
| memory | stdio | @modelcontextprotocol/server-memory 2.2.4 | no | enabled | none (data path outside Git) |
| playwright | stdio | @playwright/mcp 0.0.88 | no | enabled | Google Chrome (`--browser chrome --isolated`) |
| sequentialthinking | stdio | @modelcontextprotocol/server-sequential-thinking 2.2.2 | no | enabled | none |
| svelte | streamableHttp | remote | no | enabled | none |
| terraform | stdio | hashicorp/terraform-mcp-server (docker) | no | enabled | Docker daemon / Docker Desktop |

Notes:
* Upstream lists deepwiki as SSE (`/sse`); that endpoint now returns
  HTTP 410 Gone — DeepWiki 4.x serves streamable HTTP at `/mcp`, so the
  templates were adapted (verified 2026-12-22).
* Upstream also lists `github` (GitHub Copilot MCP) and `microsoft-docs`;
  these duplicate the existing `github-Local` and `microsoft-learn` servers
  and were intentionally not added.
### Enabling the two disabled servers

**aspire** — install the CLI, then flip `"disabled": false` in the live
config (or in the template and re-sync):
```bash
dotnet tool install -g aspire.cli   # Microsoft, verified 17.0.2
```

**huggingface** — requires a Hugging Face API token. Replace the
`__HF_TOKEN__` placeholder in the **live** config only
(`~/.cline/data/settings/cline_mcp_settings.json` on Linux,
`%USERPROFILE%\.cline\data\settings\cline_mcp_settings.json` on Windows),
then set `"disabled": false`. **Never commit the live config** — it will
contain the token. The committed templates keep the placeholder.

## Platform differences (Windows vs Linux)

| Concern | Linux | Windows |
|---|---|---|
| Live config path | `~/.cline/data/settings/cline_mcp_settings.json` | `%USERPROFILE%\.cline\data\settings\cline_mcp_settings.json` |
| `npx` invocation | direct (`npx` on PATH) | Cline spawns via cross-spawn, so bare `npx` resolves `npx.cmd`; if a spawn ever fails, wrap as `cmd /c npx ...` |
| `uvx` | `~/.local/bin/uvx` (astral uv) | `winget install astral-sh.uv`; `uvx.exe` shim ships with uv |
| Docker | daemon + user in `docker` group | Docker Desktop (WSL2 backend) |
| Browser automation | system Google Chrome via `--browser chrome` | same flag; Chrome must be installed |
| memory data file | `~/.local/share/controlops/mcp-memory/memory.json` | `%LOCALAPPDATA%\controlops\mcp-memory\memory.json` |
| Sync script | `scripts/sync_mcp_linux.sh` | `scripts/sync_mcp_windows.ps1` |

The `__MEMORY_FILE_PATH__` token is substituted per platform by the merge
engine; both paths live **outside** the Git tree.

## Synchronising skills (Microsoft + OpenAI) on Windows

The skills framework is already cross-platform: all registration scripts are
Python 3 and resolve locations via `os.path.expanduser("~")`, so the same
mechanism works on Windows (`python` instead of `python3`):

```powershell
python .\scripts\install_ms_skills.py            # Phase 3: 205 microsoft/skills
python .\scripts\register_codex_skills.py        # Phase 2D: openai/skills catalogue
python .\scripts\validate_registry.py            # re-validate frontmatter + pins
```

Notes:
* The MS installer expects the vendor clone at
  `%USERPROFILE%\.codex\vendor_imports\skills-microsoft` (same layout as
  Linux `~/.codex/vendor_imports/skills-microsoft`). It aborts on LICENSE
  drift, so re-pin only via the documented procedure.
* Skills install **disabled-first**; enable individually in the Cline Skills
  panel (toggle writes the `disabled: true` frontmatter key).
* `.skill-lock.json` is never touched by any script.

## Security

* No tokens, API keys, passwords or session data are committed. Templates
  contain only the `__HF_TOKEN__` placeholder and pinned public package
  versions.
* The **live** Cline config (which may hold local credentials such as
  `GITHUB_PERSONAL_ACCESS_TOKEN`) is never staged or committed.
* Secrets stay per-workstation; synchronisation is additive and never
  overwrites an existing entry, so local credentials survive every sync.
* MCP memory data (`memory` server) lives outside Git in the per-user data
  directory.
* Browser automation uses isolated/in-memory profiles (`--isolated` on both
  chrome-devtools and playwright); no persistent browser profile is shared
  with the user's daily browser.
* All stdio servers communicate over local pipes only; nothing is bound to a
  network interface. Do not expose them (no reverse proxies, no port
  forwarding).
* `autoApprove: []` on every server — automatic tool approval is disabled.
* Hermes runtime configuration is not modified by anything in this framework.

## Smoke testing

```bash
python3 scripts/smoke_test_mcp.py --headless            # all enabled servers
python3 scripts/smoke_test_mcp.py --only context7 svelte
python3 scripts/smoke_test_mcp.py --strict              # exit 1 on any FAIL
```

Disabled servers are reported SKIPPED and never spawned. The script performs
a real MCP `initialize` handshake and `tools/list` for stdio servers, and an
initialize POST/GET for URL transports. No credentials are requested.