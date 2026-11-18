param([int]$WaitSeconds = 150)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$exe = Join-Path $root '.runtime/cloudflared.exe'
$pidFile = Join-Path $root '.tunnel.pid.json'
$urlFile = Join-Path $root 'remote_url.txt'
$config = Get-Content -LiteralPath (Join-Path $root 'server_config.json') -Encoding UTF8 -Raw | ConvertFrom-Json
$origin = "http://127.0.0.1:$($config.port)"
try { $health = Invoke-RestMethod -Uri "$origin/health" -TimeoutSec 3 } catch { $health = $null }
if (-not $health -or $health.status -ne 'ready') {
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $root 'start_server.ps1') -WaitSeconds 240
    if ($LASTEXITCODE -ne 0) { throw 'Local model server did not start.' }
}
if (Test-Path -LiteralPath $pidFile) {
    $record = Get-Content -LiteralPath $pidFile -Encoding UTF8 -Raw | ConvertFrom-Json
    $existing = Get-CimInstance Win32_Process -Filter "ProcessId=$($record.pid)"
    if ($existing -and $existing.ExecutablePath -eq $exe) {
        if (Test-Path -LiteralPath $urlFile) { Write-Output (Get-Content -LiteralPath $urlFile -Encoding UTF8 -Raw).Trim() }
        Write-Output 'Tunnel is already running. Check /health before sharing the URL.'
        exit 0
    }
}
if (-not (Test-Path -LiteralPath $exe)) { throw 'Missing .runtime/cloudflared.exe.' }
$stderr = Join-Path $root 'logs/tunnel.stderr.log'
$stdout = Join-Path $root 'logs/tunnel.stdout.log'
$process = Start-Process -FilePath $exe -ArgumentList @('tunnel','--no-autoupdate','--protocol','http2','--url',$origin) -WorkingDirectory $root -WindowStyle Hidden -PassThru -RedirectStandardOutput $stdout -RedirectStandardError $stderr
@{pid=$process.Id;started_at=(Get-Date).ToString('o');executable=$exe;origin=$origin} | ConvertTo-Json | Set-Content -LiteralPath $pidFile -Encoding utf8
$deadline = (Get-Date).AddSeconds($WaitSeconds)
$url = $null
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 2
    $process.Refresh()
    if ($process.HasExited) { Get-Content -LiteralPath $stderr -Tail 25; throw 'Tunnel exited. Inspect tunnel logs.' }
    if (-not $url) {
        $text = (Get-Content -LiteralPath $stderr -Encoding UTF8 -Raw -ErrorAction SilentlyContinue) + (Get-Content -LiteralPath $stdout -Encoding UTF8 -Raw -ErrorAction SilentlyContinue)
        $match = [regex]::Match($text,'https://[a-z0-9-]+\.trycloudflare\.com')
        if ($match.Success) { $url = $match.Value }
    }
    if ($url) {
        try {
            $status = Invoke-RestMethod -Uri "$url/health" -TimeoutSec 5
            if ($status.status -eq 'ready') {
                $url | Set-Content -LiteralPath $urlFile -Encoding utf8
                $clientDir = Join-Path $root '组员调用包'
                if (Test-Path -LiteralPath $clientDir) { $url | Set-Content -LiteralPath (Join-Path $clientDir 'api_url.txt') -Encoding utf8 }
                @{url=$url;provider='Cloudflare Quick Tunnel';origin=$origin;pid=$process.Id;verified_at=(Get-Date).ToString('o');temporary_url=$true} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $root 'remote_access.json') -Encoding utf8
                Write-Output "Remote API ready: $url"
                Write-Output 'Keep the computer and both processes running. A newly created tunnel gets a new URL.'
                exit 0
            }
        } catch { }
    }
}
if ($url) { Write-Output "Tunnel URL allocated but not verified: $url" }
throw 'Remote health check timed out. Tunnel remains running; inspect logs before sharing its URL.'
