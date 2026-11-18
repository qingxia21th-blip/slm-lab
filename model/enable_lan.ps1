# Run this script in an administrator PowerShell if Windows blocks other members.
$ErrorActionPreference = 'Stop'
$config = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'server_config.json') -Raw | ConvertFrom-Json
$venvPython = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '.venv/Scripts/python.exe')).Path
# Windows venv launchers delegate to the base executable, which owns the socket.
$python = (& $venvPython -c 'import sys; print(sys._base_executable)').Trim()
if (-not (Test-Path -LiteralPath $python)) { throw 'Base Python executable not found.' }
$name = 'CEval-Qwen15B-Group-API'
$existing = Get-NetFirewallRule -Name $name -ErrorAction SilentlyContinue
if ($existing) { throw 'A rule with this name already exists. Inspect it before changing it.' }
New-NetFirewallRule -Name $name -DisplayName 'C-Eval Qwen 1.5B group API (local subnet)' -Direction Inbound -Action Allow -Protocol TCP -LocalPort $config.port -Program $python -RemoteAddress LocalSubnet -Profile Any | Select-Object Name,Enabled,Direction,Action
