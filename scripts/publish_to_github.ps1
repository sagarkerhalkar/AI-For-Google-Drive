param(
    [string]$Repository = "https://github.com/sagarkerhalkar/AI-For-Google-Drive.git",
    [string]$Branch = "main",
    [string]$FallbackBranch = "release/v0.4.1",
    [switch]$CreateTag
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Version = (Get-Content (Join-Path $Root "VERSION") -Raw).Trim()

function Invoke-Git {
    param([string[]]$Arguments, [switch]$AllowFailure)
    & git @Arguments
    $Code = $LASTEXITCODE
    if ($Code -ne 0 -and -not $AllowFailure) {
        throw "git $($Arguments -join ' ') failed with exit code $Code"
    }
    return $Code
}

Push-Location $Root
try {
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
        throw "Git is not installed or not available in PATH."
    }

    if (-not (Test-Path ".git")) {
        Invoke-Git @("init") | Out-Null
    }

    Invoke-Git @("config", "user.name", "Sagar Kerhalkar") | Out-Null
    Invoke-Git @("config", "user.email", "85802314+sagarkerhalkar@users.noreply.github.com") | Out-Null

    $Remotes = @(& git remote)
    if ($Remotes -contains "origin") {
        Invoke-Git @("remote", "set-url", "origin", $Repository) | Out-Null
    }
    else {
        Invoke-Git @("remote", "add", "origin", $Repository) | Out-Null
    }

    Invoke-Git @("add", "-A") | Out-Null
    & git diff --cached --quiet
    if ($LASTEXITCODE -ne 0) {
        Invoke-Git @("commit", "-m", "release: AI for Google Drive v$Version") | Out-Null
    }
    else {
        Write-Host "No uncommitted source changes; publishing the existing commit." -ForegroundColor Yellow
    }

    Invoke-Git @("branch", "-M", $Branch) | Out-Null
    $PushCode = Invoke-Git @("push", "-u", "origin", $Branch) -AllowFailure

    $PublishedBranch = $Branch
    if ($PushCode -ne 0) {
        Write-Host "Direct push to '$Branch' was blocked. Creating safe fallback branch '$FallbackBranch'." -ForegroundColor Yellow
        Invoke-Git @("checkout", "-B", $FallbackBranch) | Out-Null
        Invoke-Git @("push", "-u", "origin", $FallbackBranch) | Out-Null
        $PublishedBranch = $FallbackBranch

        if (Get-Command gh -ErrorAction SilentlyContinue) {
            & gh pr create --repo "sagarkerhalkar/AI-For-Google-Drive" --base "main" --head $FallbackBranch --title "Release v$Version" --body "Incremental source release v$Version with tests, documentation, and quality evidence."
            if ($LASTEXITCODE -eq 0) {
                Write-Host "Pull request created." -ForegroundColor Green
            }
        }
        else {
            Write-Host "Branch pushed. Open a pull request from '$FallbackBranch' to 'main' in GitHub." -ForegroundColor Yellow
        }
    }

    if ($CreateTag) {
        $Tag = "v$Version"
        $ExistingTag = & git tag --list $Tag
        if (-not $ExistingTag) {
            Invoke-Git @("tag", "-a", $Tag, "-m", "AI for Google Drive $Tag") | Out-Null
        }
        Invoke-Git @("push", "origin", $Tag) | Out-Null
    }

    $Sha = (& git rev-parse HEAD).Trim()
    Write-Host "GitHub source published successfully." -ForegroundColor Green
    Write-Host "Repository: $Repository" -ForegroundColor Green
    Write-Host "Branch: $PublishedBranch" -ForegroundColor Green
    Write-Host "Commit: $Sha" -ForegroundColor Green
}
finally {
    Pop-Location
}
