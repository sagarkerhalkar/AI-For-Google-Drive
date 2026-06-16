$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$EnvFile = Join-Path $Root ".env"
$Python = Join-Path $Root ".venv\Scripts\python.exe"
$Psql = "C:\Program Files\PostgreSQL\18\bin\psql.exe"

if (-not (Test-Path $EnvFile)) { throw ".env was not found at $EnvFile" }
if (-not (Test-Path $Psql)) { throw "psql.exe was not found at $Psql" }
if (-not (Test-Path $Python)) { throw "Python virtual environment was not found at $Python" }

Write-Host "The ai_drive_app password will be rotated without placing it in command history." -ForegroundColor Yellow
Write-Host "First enter the ai_drive_admin password, then enter a NEW ai_drive_app password twice." -ForegroundColor Cyan

& $Psql -h 127.0.0.1 -p 5434 -U ai_drive_admin -d postgres -c "\password ai_drive_app"
if ($LASTEXITCODE -ne 0) { throw "PostgreSQL password rotation failed." }

$SecurePassword = Read-Host "Re-enter the NEW ai_drive_app password once to update .env" -AsSecureString
$Ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($SecurePassword)
try { $PlainPassword = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($Ptr) }
finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($Ptr) }

$EncodedPassword = [uri]::EscapeDataString($PlainPassword)
$NewDatabaseUrl = "DATABASE_URL=postgresql+psycopg://ai_drive_app:$EncodedPassword@127.0.0.1:5434/ai_for_google_drive"
$Lines = Get-Content $EnvFile
$Found = $false
$Updated = foreach ($Line in $Lines) {
    if ($Line -match '^DATABASE_URL=') {
        $Found = $true
        $NewDatabaseUrl
    } else {
        $Line
    }
}
if (-not $Found) { $Updated += $NewDatabaseUrl }
[IO.File]::WriteAllLines($EnvFile, [string[]]$Updated, (New-Object Text.UTF8Encoding($false)))
Remove-Variable PlainPassword, EncodedPassword, SecurePassword -ErrorAction SilentlyContinue

Push-Location (Join-Path $Root "backend")
try {
    & $Python -m app.cli check-db
    if ($LASTEXITCODE -ne 0) { throw "The new password was saved, but the application database login test failed." }
} finally { Pop-Location }

Write-Host "Database password rotated and .env updated successfully." -ForegroundColor Green
