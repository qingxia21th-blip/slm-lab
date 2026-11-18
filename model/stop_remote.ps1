$ErrorActionPreference = 'Stop'
$pidFile = Join-Path $PSScriptRoot '.tunnel.pid.json'
if (-not (Test-Path -LiteralPath $pidFile)) { Write-Output 'No tunnel PID record.'; exit 0 }
$record = Get-Content -LiteralPath $pidFile -Encoding UTF8 -Raw | ConvertFrom-Json
$process = Get-CimInstance Win32_Process -Filter "ProcessId=$($record.pid)"
if (-not $process) { Write-Output 'Tunnel is already stopped.'; exit 0 }
$exe = Join-Path $PSScriptRoot '.runtime/cloudflared.exe'
if ($process.ExecutablePath -ne $exe) { throw 'PID is not our tunnel; refusing to stop it.' }
Stop-Process -Id $record.pid
Remove-Item -LiteralPath $pidFile
Write-Output 'Remote tunnel stopped. The local model service was left running.'
