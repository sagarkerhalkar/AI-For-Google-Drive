$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $ProjectRoot "backend"
$Frontend = Join-Path $ProjectRoot "frontend"
$EnvFile = Join-Path $ProjectRoot ".env"
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$AlembicEnv = Join-Path $Backend "alembic\env.py"
$PgBin = "C:\Program Files\PostgreSQL\18\bin"

function Invoke-NativeChecked {
    param(
        [Parameter(Mandatory = $true)][string]$FilePath,
        [Parameter(ValueFromRemainingArguments = $true)][string[]]$Arguments
    )
    & $FilePath @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed with exit code ${LASTEXITCODE}: $FilePath $($Arguments -join ' ')"
    }
}

Write-Host "AI for Google Drive v0.2.0 repair -> v0.2.1" -ForegroundColor Cyan
Write-Host "This repairs Alembic URL handling and incomplete npm dependencies." -ForegroundColor Yellow

if (Test-Path (Join-Path $PSScriptRoot "stop_all.ps1")) {
    & (Join-Path $PSScriptRoot "stop_all.ps1")
}

foreach ($Required in @($Python, $EnvFile, $AlembicEnv, (Join-Path $Frontend "package.json"))) {
    if (-not (Test-Path $Required)) { throw "Required file not found: $Required" }
}

Write-Host "SECURITY: the previous database password appeared in a shared log." -ForegroundColor Red
$Rotate = Read-Host "Rotate ai_drive_app database password now? Type Y to continue"
if ($Rotate -match '^[Yy]$') {
    Write-Host "First enter the ai_drive_admin password, then create a NEW ai_drive_app password twice." -ForegroundColor Yellow
    & "$PgBin\psql.exe" -h 127.0.0.1 -p 5434 -U ai_drive_admin -d postgres -c "\password ai_drive_app"
    if ($LASTEXITCODE -ne 0) { throw "Database password rotation failed." }

    $SecureNewPassword = Read-Host "Enter the SAME new ai_drive_app password once more to update .env" -AsSecureString
    $Ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($SecureNewPassword)
    try { $NewPassword = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($Ptr) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($Ptr) }
    $Encoded = [uri]::EscapeDataString($NewPassword)
    $EnvText = [IO.File]::ReadAllText($EnvFile)
    $NewUrl = "DATABASE_URL=postgresql+psycopg://ai_drive_app:$Encoded@127.0.0.1:5434/ai_for_google_drive"
    if ($EnvText -match '(?m)^DATABASE_URL=.*$') {
        $EnvText = [regex]::Replace($EnvText, '(?m)^DATABASE_URL=.*$', $NewUrl)
    } else {
        $EnvText = $EnvText.TrimEnd() + "`r`n$NewUrl`r`n"
    }
    [IO.File]::WriteAllText($EnvFile, $EnvText, (New-Object Text.UTF8Encoding($false)))
    Remove-Variable NewPassword, Encoded -ErrorAction SilentlyContinue
    Write-Host ".env database password updated." -ForegroundColor Green
} else {
    throw "Repair stopped. Rotate the exposed database password before continuing."
}

Write-Host "Patching Alembic percent-sign handling..." -ForegroundColor Cyan
$AlembicText = [IO.File]::ReadAllText($AlembicEnv)
$OldLine = 'config.set_main_option("sqlalchemy.url", settings.database_url)'
$NewLine = 'config.set_main_option("sqlalchemy.url", settings.database_url.replace("%", "%%"))'
if ($AlembicText.Contains($OldLine)) {
    $AlembicText = $AlembicText.Replace($OldLine, $NewLine)
    [IO.File]::WriteAllText($AlembicEnv, $AlembicText, (New-Object Text.UTF8Encoding($false)))
}

Write-Host "Reinstalling frontend dependencies from the public npm registry..." -ForegroundColor Cyan
Push-Location $Frontend
try {
    Remove-Item (Join-Path $Frontend "node_modules") -Recurse -Force -ErrorAction SilentlyContinue
    $Lock = Join-Path $Frontend "package-lock.json"
    if (Test-Path $Lock) {
        $LockText = [IO.File]::ReadAllText($Lock)
        $LockText = $LockText.Replace(
            'https://packages.applied-caas-gateway1.internal.api.openai.org/artifactory/api/npm/npm-public/',
            'https://registry.npmjs.org/'
        )
        [IO.File]::WriteAllText($Lock, $LockText, (New-Object Text.UTF8Encoding($false)))
    }

    npm cache verify
    npm ci --include=dev --registry=https://registry.npmjs.org/ --no-audit --no-fund
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "npm ci failed. Rebuilding package-lock.json."
        Remove-Item (Join-Path $Frontend "node_modules") -Recurse -Force -ErrorAction SilentlyContinue
        Remove-Item $Lock -Force -ErrorAction SilentlyContinue
        npm install --include=dev --registry=https://registry.npmjs.org/ --no-audit --no-fund
        if ($LASTEXITCODE -ne 0) { throw "npm dependency installation failed." }
    }
    if (-not (Test-Path (Join-Path $Frontend "node_modules\.bin\vite.cmd"))) { throw "vite.cmd is still missing." }
    if (-not (Test-Path (Join-Path $Frontend "node_modules\.bin\tsc.cmd"))) { throw "tsc.cmd is still missing." }
} finally { Pop-Location }

Write-Host "Applying database migrations..." -ForegroundColor Cyan
Push-Location $Backend
try {
    Invoke-NativeChecked $Python -m app.cli check-db
    Invoke-NativeChecked $Python -m alembic upgrade head
    Invoke-NativeChecked $Python -m alembic current
    $UserCountText = & $Python -m app.cli user-count
    if ($LASTEXITCODE -ne 0) { throw "Could not query users." }
    $UserCount = [int]($UserCountText | Select-Object -Last 1)
} finally { Pop-Location }

if ($UserCount -eq 0) {
    Write-Host "Create the first organisation administrator." -ForegroundColor Cyan
    $AdminEmail = Read-Host "Administrator email"
    $AdminName = Read-Host "Administrator full name"
    $Organization = Read-Host "Organisation name"
    Push-Location $Backend
    try {
        Invoke-NativeChecked $Python -m app.cli bootstrap-admin --email $AdminEmail --name $AdminName --organization $Organization
    } finally { Pop-Location }
}

Write-Host "Running backend tests..." -ForegroundColor Cyan
Push-Location $Backend
try { Invoke-NativeChecked $Python -m pytest -q }
finally { Pop-Location }

Write-Host "Building frontend..." -ForegroundColor Cyan
Push-Location $Frontend
try {
    npm run build
    if ($LASTEXITCODE -ne 0) { throw "Frontend build failed." }
} finally { Pop-Location }

Write-Host "Repair completed successfully." -ForegroundColor Green
Write-Host "Start the application with .\scripts\start_all.ps1" -ForegroundColor Cyan
