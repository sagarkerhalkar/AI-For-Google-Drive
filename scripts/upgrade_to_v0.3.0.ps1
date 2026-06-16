param(
    [string]$PreviousRoot = "D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.2.0"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"
$VenvPython = Join-Path $Root ".venv\Scripts\python.exe"
$PreviousEnv = Join-Path $PreviousRoot ".env"
$CurrentEnv = Join-Path $Root ".env"

function Invoke-Checked {
    param(
        [string]$FilePath,
        [string[]]$Arguments,
        [string]$WorkingDirectory
    )

    Push-Location $WorkingDirectory
    try {
        & $FilePath @Arguments
        if ($LASTEXITCODE -ne 0) {
            throw "Command failed with exit code ${LASTEXITCODE}: $FilePath $($Arguments -join ' ')"
        }
    }
    finally {
        Pop-Location
    }
}

function Set-DotEnvValue {
    param([string]$Path, [string]$Name, [string]$Value)

    $Lines = if (Test-Path $Path) { Get-Content $Path } else { @() }
    $Pattern = "^" + [regex]::Escape($Name) + "="
    $Found = $false
    $Updated = foreach ($Line in $Lines) {
        if ($Line -match $Pattern) {
            $Found = $true
            "$Name=$Value"
        }
        else {
            $Line
        }
    }
    if (-not $Found) {
        $Updated += "$Name=$Value"
    }
    $Utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllLines($Path, $Updated, $Utf8NoBom)
}

Write-Host "AI for Google Drive upgrade to v0.3.0" -ForegroundColor Cyan
Write-Host "New feature: permission-aware Drive Search with filters and pagination." -ForegroundColor Cyan

if (-not (Test-Path $PreviousEnv)) {
    throw "Previous .env was not found: $PreviousEnv"
}

if (Test-Path $CurrentEnv) {
    $Backup = "$CurrentEnv.backup-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
    Copy-Item $CurrentEnv $Backup -Force
    Write-Host "Current .env backup: $Backup" -ForegroundColor Yellow
}

Copy-Item $PreviousEnv $CurrentEnv -Force
Set-DotEnvValue -Path $CurrentEnv -Name "APP_VERSION" -Value "0.3.0"
Write-Host "Copied secure runtime configuration from v0.2.0." -ForegroundColor Green

$Postgres = Get-Service -Name "PostgreSQL18-AIDrive-5434" -ErrorAction SilentlyContinue
if (-not $Postgres -or $Postgres.Status -ne "Running") {
    throw "PostgreSQL18-AIDrive-5434 must be running before upgrade."
}

foreach ($Port in @(3000, 8000)) {
    $Listener = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    if ($Listener) {
        throw "Port $Port is still listening. Stop the old application before running this upgrade."
    }
}

if (-not (Test-Path $VenvPython)) {
    Write-Host "Creating Python virtual environment..." -ForegroundColor Cyan
    & py -m venv (Join-Path $Root ".venv")
    if ($LASTEXITCODE -ne 0) {
        throw "Could not create the Python virtual environment."
    }
}

Write-Host "Installing backend packages..." -ForegroundColor Cyan
Invoke-Checked -FilePath $VenvPython -Arguments @("-m", "pip", "install", "--upgrade", "pip") -WorkingDirectory $Root
Invoke-Checked -FilePath $VenvPython -Arguments @("-m", "pip", "install", "-r", (Join-Path $Backend "requirements.txt")) -WorkingDirectory $Root

Write-Host "Installing frontend packages..." -ForegroundColor Cyan
Invoke-Checked -FilePath "npm.cmd" -Arguments @("ci", "--no-audit", "--no-fund") -WorkingDirectory $Frontend

Write-Host "Applying database migrations..." -ForegroundColor Cyan
Invoke-Checked -FilePath $VenvPython -Arguments @("-m", "alembic", "upgrade", "head") -WorkingDirectory $Backend

Write-Host "Running backend tests..." -ForegroundColor Cyan
Invoke-Checked -FilePath $VenvPython -Arguments @("-m", "pytest", "-q") -WorkingDirectory $Backend

Write-Host "Building frontend..." -ForegroundColor Cyan
Invoke-Checked -FilePath "npm.cmd" -Arguments @("run", "build") -WorkingDirectory $Frontend

Write-Host "" 
Write-Host "Upgrade completed successfully." -ForegroundColor Green
Write-Host "Start with: powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\start_all.ps1" -ForegroundColor Green
