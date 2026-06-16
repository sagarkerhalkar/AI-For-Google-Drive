[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$EnvPath = Join-Path $ProjectRoot ".env"
$PythonPath = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$BackendPath = Join-Path $ProjectRoot "backend"
$RedirectUri = "http://localhost:8000/api/v1/google/callback"
$Scopes = "https://www.googleapis.com/auth/drive.metadata.readonly openid email profile"

function ConvertFrom-SecureValue {
    param([Security.SecureString]$SecureValue)
    $Pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($SecureValue)
    try {
        return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($Pointer)
    }
    finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($Pointer)
    }
}

function ConvertTo-DotEnvValue {
    param([string]$Value)
    if ($Value.Contains("`r") -or $Value.Contains("`n")) {
        throw "Environment values cannot contain line breaks."
    }
    $Escaped = $Value.Replace("\", "\\").Replace('"', '\"')
    return '"' + $Escaped + '"'
}

function Set-DotEnvValue {
    param(
        [System.Collections.Generic.List[string]]$Lines,
        [string]$Name,
        [string]$Value
    )

    $Prefix = $Name + "="
    $Replacement = $Prefix + (ConvertTo-DotEnvValue -Value $Value)
    $Found = $false

    for ($Index = 0; $Index -lt $Lines.Count; $Index++) {
        if ($Lines[$Index].StartsWith($Prefix, [StringComparison]::OrdinalIgnoreCase)) {
            $Lines[$Index] = $Replacement
            $Found = $true
            break
        }
    }

    if (-not $Found) {
        $Lines.Add($Replacement)
    }
}

if (-not (Test-Path $EnvPath)) {
    throw "Missing .env file: $EnvPath. Run the native setup first."
}

Write-Host "AI for Google Drive - Google OAuth configuration" -ForegroundColor Cyan
Write-Host "This script stores the client secret in the local .env file only." -ForegroundColor Yellow
Write-Host "It never prints the secret." -ForegroundColor Yellow
Write-Host ""

$ClientId = (Read-Host "Paste Google OAuth Client ID").Trim()
if ([string]::IsNullOrWhiteSpace($ClientId)) {
    throw "Client ID is required."
}
if (-not $ClientId.EndsWith(".apps.googleusercontent.com", [StringComparison]::OrdinalIgnoreCase)) {
    throw "The Client ID does not look like a Google OAuth client ID."
}

$SecureClientSecret = Read-Host "Paste Google OAuth Client Secret" -AsSecureString
$ClientSecret = ConvertFrom-SecureValue -SecureValue $SecureClientSecret
if ([string]::IsNullOrWhiteSpace($ClientSecret)) {
    throw "Client secret is required."
}

$Timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$BackupPath = "$EnvPath.backup-$Timestamp"
Copy-Item $EnvPath $BackupPath -Force

$Lines = [System.Collections.Generic.List[string]]::new()
foreach ($Line in [System.IO.File]::ReadAllLines($EnvPath)) {
    $Lines.Add($Line)
}

Set-DotEnvValue -Lines $Lines -Name "GOOGLE_CLIENT_ID" -Value $ClientId
Set-DotEnvValue -Lines $Lines -Name "GOOGLE_CLIENT_SECRET" -Value $ClientSecret
Set-DotEnvValue -Lines $Lines -Name "GOOGLE_REDIRECT_URI" -Value $RedirectUri
Set-DotEnvValue -Lines $Lines -Name "GOOGLE_SCOPES" -Value $Scopes
Set-DotEnvValue -Lines $Lines -Name "APP_VERSION" -Value "0.3.4"

$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllLines($EnvPath, $Lines, $Utf8NoBom)
$ClientSecret = $null

Write-Host ""
Write-Host "Google OAuth settings saved." -ForegroundColor Green
Write-Host "Backup: $BackupPath" -ForegroundColor DarkGray
Write-Host "Redirect URI: $RedirectUri" -ForegroundColor Cyan
Write-Host "Scopes: $Scopes" -ForegroundColor Cyan

if (Test-Path $PythonPath) {
    Push-Location $BackendPath
    try {
        & $PythonPath -m app.cli google-config-status
        if ($LASTEXITCODE -ne 0) {
            throw "The application could not validate the Google OAuth configuration."
        }
    }
    finally {
        Pop-Location
    }
}
else {
    Write-Host "Python virtual environment was not found; settings were saved but not runtime-validated." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Restart the application, sign in, and click Connect Google Drive." -ForegroundColor Green
