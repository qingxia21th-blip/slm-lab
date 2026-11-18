$ErrorActionPreference = 'Stop'
$pidFile = Join-Path $PSScriptRoot '.server.pid.json'
if (-not (Test-Path -LiteralPath $pidFile)) { Write-Output 'No PID record.'; exit 0 }
$record = Get-Content -LiteralPath $pidFile -Encoding UTF8 -Raw | ConvertFrom-Json
$process = Get-CimInstance Win32_Process -Filter "ProcessId=$($record.pid)"
if (-not $process) { Write-Output 'Server is already stopped.'; exit 0 }
$script = Join-Path $PSScriptRoot 'server.py'
if (-not $process.CommandLine.Contains($script)) { throw 'PID belongs to another process; refusing to stop it.' }
$config = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'server_config.json') -Encoding UTF8 -Raw | ConvertFrom-Json
$status = $null
try { $status = Invoke-RestMethod -Uri "http://127.0.0.1:$($config.port)/health" -TimeoutSec 3 } catch { }
if ($status -and $status.pending_requests -gt 0) { throw 'Requests are still active or queued. Wait for them to finish before stopping.' }
Stop-Process -Id $record.pid
Remove-Item -LiteralPath $pidFile
Write-Output 'Server stopped. Wait for active experiments to finish before using this script.'
