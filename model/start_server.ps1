param([int]$WaitSeconds = 180)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$python = Join-Path $root '.venv/Scripts/python.exe'
$script = Join-Path $root 'server.py'
$config = Get-Content -LiteralPath (Join-Path $root 'server_config.json') -Encoding UTF8 -Raw | ConvertFrom-Json
$health = "http://127.0.0.1:$($config.port)/health"
$pidFile = Join-Path $root '.server.pid.json'
if (Test-Path -LiteralPath $pidFile) {
    $record = Get-Content -LiteralPath $pidFile -Encoding UTF8 -Raw | ConvertFrom-Json
    $running = Get-CimInstance Win32_Process -Filter "ProcessId=$($record.pid)"
    if ($running -and $running.CommandLine.Contains($script)) {
        try {
            $status = Invoke-RestMethod -Uri $health -TimeoutSec 3
            Write-Output "Already running: $($status.status), PID $($record.pid), port $($config.port)."
            exit 0
        } catch { throw 'Our server process exists but is not ready. Check logs/server.stderr.log.' }
    }
}
if (Get-NetTCPConnection -State Listen -LocalPort $config.port -ErrorAction SilentlyContinue) {
    throw "Port $($config.port) is already occupied. No existing process was stopped."
}
if (-not (Test-Path -LiteralPath (Join-Path $root '.api_key'))) { throw 'Missing .api_key.' }
New-Item -ItemType Directory -Force -Path (Join-Path $root 'logs') | Out-Null
$env:PYTHONIOENCODING = 'utf-8'
$process = Start-Process -FilePath $python -ArgumentList @('-u', ('"' + $script + '"')) -WorkingDirectory $root -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $root 'logs/server.stdout.log') -RedirectStandardError (Join-Path $root 'logs/server.stderr.log')
@{pid=$process.Id; started_at=(Get-Date).ToString('o'); script=$script} | ConvertTo-Json | Set-Content -LiteralPath $pidFile -Encoding utf8
$deadline = (Get-Date).AddSeconds($WaitSeconds)
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 2
    $process.Refresh()
    if ($process.HasExited) {
        Get-Content -LiteralPath (Join-Path $root 'logs/server.stderr.log') -Tail 35
        throw 'Server exited during startup.'
    }
    try {
        $status = Invoke-RestMethod -Uri $health -TimeoutSec 2
        if ($status.status -eq 'ready') {
            # Windows venv python.exe may launch a child using the base interpreter.
            $owner = Get-NetTCPConnection -State Listen -LocalPort $config.port | Select-Object -First 1 -ExpandProperty OwningProcess
            $ownerProcess = Get-CimInstance Win32_Process -Filter "ProcessId=$owner"
            if (-not $ownerProcess.CommandLine.Contains($script)) { throw 'Listener is not our server.' }
            @{pid=$owner; launcher_pid=$process.Id; started_at=(Get-Date).ToString('o'); script=$script} | ConvertTo-Json | Set-Content -LiteralPath $pidFile -Encoding utf8
            Write-Output "Ready. PID $owner. Local: http://127.0.0.1:$($config.port)"
            Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' } | ForEach-Object { Write-Output "LAN candidate: http://$($_.IPAddress):$($config.port) (firewall/network must allow access)" }
            exit 0
        }
    } catch { }
}
throw 'Startup is taking longer than expected. Process remains running; inspect logs and /health.'
