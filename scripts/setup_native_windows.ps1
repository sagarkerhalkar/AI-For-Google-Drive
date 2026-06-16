param(
    [switch]$SkipBrowserSmoke
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $ProjectRoot "backend"
$Frontend = Join-Path $ProjectRoot "frontend"
$Venv = Join-Path $ProjectRoot ".venv"
$EnvFile = Join-Path $ProjectRoot ".env"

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

Write-Host "AI for Google Drive v0.3.4 - Native Windows setup" -ForegroundColor Cyan
Write-Host "This setup uses Web 3000, API 8000, PostgreSQL 5434." -ForegroundColor Yellow
Write-Host "It will not touch ports 80, 8080, 2277, 2278, 5433, or 9000." -ForegroundColor Yellow

$PgReadyExe = "C:\Program Files\PostgreSQL\18\bin\pg_isready.exe"
if (-not (Test-Path $PgReadyExe)) { throw "PostgreSQL 18 pg_isready.exe was not found." }
& $PgReadyExe -h 127.0.0.1 -p 5434 -d ai_for_google_drive
if ($LASTEXITCODE -ne 0) { throw "PostgreSQL on 127.0.0.1:5434 is not ready." }

$PythonCommand = $null
$PythonCandidates = @(
    @{ Exe = "py"; Args = @("-3.13") },
    @{ Exe = "py"; Args = @("-3.12") },
    @{ Exe = "py"; Args = @("-3.14") },
    @{ Exe = "py"; Args = @() }
)
foreach ($candidate in $PythonCandidates) {
    try {
        & $candidate.Exe @($candidate.Args) --version *> $null
        if ($LASTEXITCODE -eq 0) { $PythonCommand = $candidate; break }
    } catch {}
}
if (-not $PythonCommand) { throw "Python was not found." }

if (-not (Get-Command node -ErrorAction SilentlyContinue)) { throw "Node.js was not found." }
if (-not (Get-Command npm.cmd -ErrorAction SilentlyContinue)) { throw "npm was not found." }
$NodeText = (& node --version).Trim().TrimStart('v')
$NodeParts = $NodeText.Split('.')
$NodeMajor = [int]$NodeParts[0]
$NodeMinor = [int]$NodeParts[1]
$NodeSupported = (($NodeMajor -eq 20 -and $NodeMinor -ge 19) -or ($NodeMajor -ge 22))
if (-not $NodeSupported) {
    throw "Node.js $NodeText is unsupported. Install Node.js 20.19+ or 22.12+."
}
Write-Host "Node.js version accepted: $NodeText" -ForegroundColor Green

$PythonExe = $PythonCommand.Exe
$PythonArgs = @($PythonCommand.Args)

Write-Host "Validating locked port policy..." -ForegroundColor Cyan
& $PythonExe @PythonArgs (Join-Path $PSScriptRoot "check_ports.py") --check-live
if ($LASTEXITCODE -ne 0) { throw "Port validation failed." }

if (-not (Test-Path $Venv)) {
    Write-Host "Creating Python virtual environment..." -ForegroundColor Cyan
    & $PythonExe @PythonArgs -m venv $Venv
    if ($LASTEXITCODE -ne 0) { throw "Python virtual environment creation failed." }
}
$Python = Join-Path $Venv "Scripts\python.exe"
if (-not (Test-Path $Python)) { throw "Virtual environment Python was not found." }

Write-Host "Installing backend packages..." -ForegroundColor Cyan
Invoke-NativeChecked $Python -m pip install --upgrade pip
Invoke-NativeChecked $Python -m pip install -r (Join-Path $Backend "requirements.txt")
Invoke-NativeChecked $Python -m pip install ruff

Write-Host "Installing frontend packages..." -ForegroundColor Cyan
Push-Location $Frontend
try {
    npm cache verify
    if ($LASTEXITCODE -ne 0) { Write-Warning "npm cache verification returned a non-zero result; continuing with clean install." }

    npm ci --include=dev --registry=https://registry.npmjs.org/ --no-audit --no-fund
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "npm ci failed. Rebuilding dependencies and lock file from package.json."
        Remove-Item (Join-Path $Frontend "node_modules") -Recurse -Force -ErrorAction SilentlyContinue
        Remove-Item (Join-Path $Frontend "package-lock.json") -Force -ErrorAction SilentlyContinue
        npm install --include=dev --registry=https://registry.npmjs.org/ --no-audit --no-fund
        if ($LASTEXITCODE -ne 0) { throw "Frontend package installation failed." }
    }

    if (-not (Test-Path (Join-Path $Frontend "node_modules\.bin\vite.cmd"))) {
        throw "Vite was not installed. Frontend dependencies are incomplete."
    }
    if (-not (Test-Path (Join-Path $Frontend "node_modules\.bin\tsc.cmd"))) {
        throw "TypeScript was not installed. Frontend dependencies are incomplete."
    }
} finally { Pop-Location }

if (-not (Test-Path $EnvFile)) {
    $SecureDbPassword = Read-Host "Enter the password for PostgreSQL user ai_drive_app" -AsSecureString
    $Ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($SecureDbPassword)
    try { $DbPassword = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($Ptr) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($Ptr) }
    $EncodedDbPassword = [uri]::EscapeDataString($DbPassword)
    $JwtSecret = & $Python -c "import secrets; print(secrets.token_urlsafe(64))"
    if ($LASTEXITCODE -ne 0) { throw "JWT secret generation failed." }
    $FernetKey = & $Python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
    if ($LASTEXITCODE -ne 0) { throw "Encryption key generation failed." }
    $Content = @"
APP_NAME=AI for Google Drive
APP_VERSION=0.3.4
ENVIRONMENT=development
API_HOST=127.0.0.1
API_PORT=8000
WEB_ORIGIN=http://localhost:3000
DATABASE_URL=postgresql+psycopg://ai_drive_app:$EncodedDbPassword@127.0.0.1:5434/ai_for_google_drive
JWT_SECRET=$JwtSecret
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=480
RESET_TOKEN_EXPIRE_MINUTES=30
TOKEN_ENCRYPTION_KEY=$FernetKey
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GOOGLE_REDIRECT_URI=http://localhost:8000/api/v1/google/callback
GOOGLE_SCOPES=https://www.googleapis.com/auth/drive.metadata.readonly openid email profile
"@
    [IO.File]::WriteAllText($EnvFile, $Content, (New-Object Text.UTF8Encoding($false)))
    Remove-Variable DbPassword, EncodedDbPassword -ErrorAction SilentlyContinue
    Write-Host ".env created securely." -ForegroundColor Green
} else {
    Write-Host ".env already exists; keeping current configuration." -ForegroundColor Yellow
}

Write-Host "Checking database connection and applying migrations..." -ForegroundColor Cyan
Push-Location $Backend
try {
    Invoke-NativeChecked $Python -m app.cli check-db
    Invoke-NativeChecked $Python -m alembic upgrade head
    Invoke-NativeChecked $Python -m alembic current
} finally { Pop-Location }

Push-Location $Backend
try {
    $UserCountText = & $Python -m app.cli user-count
    if ($LASTEXITCODE -ne 0) { throw "Could not query users after migration." }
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
} else {
    Write-Host "$UserCount existing user account(s) found; administrator bootstrap skipped." -ForegroundColor Yellow
}

Write-Host "Running compile, static analysis, coverage and requirement tests..." -ForegroundColor Cyan
Invoke-NativeChecked $Python -m compileall -q (Join-Path $Backend "app")
Invoke-NativeChecked $Python -m ruff check (Join-Path $Root "backend") (Join-Path $Root "scripts\verify_requirement_traceability.py")
Push-Location $Backend
try { Invoke-NativeChecked $Python -m pytest -q --cov=app --cov-report=term-missing --cov-fail-under=60 }
finally { Pop-Location }
Invoke-NativeChecked $Python -m pytest -q (Join-Path $Root "tests")
Invoke-NativeChecked $Python (Join-Path $Root "scripts\verify_requirement_traceability.py")

Write-Host "Building frontend..." -ForegroundColor Cyan
Push-Location $Frontend
try {
    npm run build
    if ($LASTEXITCODE -ne 0) { throw "Frontend build failed." }
    if (-not $SkipBrowserSmoke) {
        npx playwright install chromium
        if ($LASTEXITCODE -ne 0) { throw "Playwright Chromium installation failed." }
        npm run test:e2e:smoke
        if ($LASTEXITCODE -ne 0) { throw "Browser smoke tests failed." }
    }
} finally { Pop-Location }

Write-Host "Setup completed successfully." -ForegroundColor Green
Write-Host "Run .\scripts\start_all.ps1" -ForegroundColor Cyan
