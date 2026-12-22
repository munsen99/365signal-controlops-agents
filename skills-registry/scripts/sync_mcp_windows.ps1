# Synchronise the canonical MCP template into the live Cline MCP configuration
# on Windows. Additive-only, idempotent, backs up first. See MCP-README.md.
#
# Usage (PowerShell):
#   .\scripts\sync_mcp_windows.ps1              # merge into %USERPROFILE%\.cline\data\settings\cline_mcp_settings.json
#   .\scripts\sync_mcp_windows.ps1 -DryRun     # preview
#   .\scripts\sync_mcp_windows.ps1 -Live "D:\alt\cline_mcp_settings.json"
#
# If script execution is blocked: powershell -ExecutionPolicy Bypass -File .\scripts\sync_mcp_windows.ps1
[CmdletBinding()]
param(
    [switch]$DryRun,
    [string]$Live
)

$ErrorActionPreference = 'Stop'
$scriptDir = Split-Path -Parent $PSCommandPath
$merge = Join-Path $scriptDir 'merge_mcp_config.py'

if (-not (Test-Path $merge)) { Write-Error "merge engine missing: $merge"; exit 1 }

$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) { $python = Get-Command py -ErrorAction SilentlyContinue }
if (-not $python) { Write-Error 'Python not found on PATH (install Python 3 or add to PATH)'; exit 1 }

$pyArgs = @($merge, '--platform', 'windows')
if ($DryRun) { $pyArgs += '--dry-run' }
if ($Live) { $pyArgs += @('--live', $Live) }
if ($env:CLINE_MCP_SETTINGS -and -not $Live) { $pyArgs += @('--live', $env:CLINE_MCP_SETTINGS) }

& $python.Source @pyArgs
exit $LASTEXITCODE