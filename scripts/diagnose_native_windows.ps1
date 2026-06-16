$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent $PSScriptRoot
Write-Host "AI for Google Drive diagnostics - v0.3.4" -ForegroundColor Cyan
Write-Host "Root: $Root"

$checks = @(
    @{ Name = "PostgreSQL service"; Action = { (Get-Service "PostgreSQL18-AIDrive-5434" -ErrorAction Stop).Status -eq "Running" } },
    @{ Name = "Web port 3000"; Action = { [bool](Get-NetTCPConnection -LocalPort 3000 -State Listen -ErrorAction SilentlyContinue) } },
    @{ Name = "API port 8000"; Action = { [bool](Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) } },
    @{ Name = "Reserved port 5433 untouched"; Action = { [bool](Get-NetTCPConnection -LocalPort 5433 -State Listen -ErrorAction SilentlyContinue) } },
    @{ Name = ".env present"; Action = { Test-Path (Join-Path $Root ".env") } },
    @{ Name = "Python virtual environment"; Action = { Test-Path (Join-Path $Root ".venv\Scripts\python.exe") } },
    @{ Name = "Frontend build"; Action = { Test-Path (Join-Path $Root "frontend\dist\index.html") } }
)

foreach ($check in $checks) {
    try { $ok = & $check.Action } catch { $ok = $false }
    $label = if ($ok) { "OK" } else { "CHECK" }
    $color = if ($ok) { "Green" } else { "Yellow" }
    Write-Host ("[{0}] {1}" -f $label, $check.Name) -ForegroundColor $color
}

try {
    $health = Invoke-RestMethod "http://127.0.0.1:8000/health" -TimeoutSec 8
    Write-Host "[OK] API health: $($health.status), database: $($health.database), version: $($health.version)" -ForegroundColor Green
}
catch { Write-Host "[CHECK] API health unavailable: $($_.Exception.Message)" -ForegroundColor Yellow }

try {
    $web = Invoke-WebRequest "http://127.0.0.1:3000" -UseBasicParsing -TimeoutSec 8
    Write-Host "[OK] Web HTTP status: $($web.StatusCode)" -ForegroundColor Green
}
catch { Write-Host "[CHECK] Web unavailable: $($_.Exception.Message)" -ForegroundColor Yellow }
