$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$PgReady = & "C:\Program Files\PostgreSQL\18\bin\pg_isready.exe" -h 127.0.0.1 -p 5434 -d ai_for_google_drive
if ($LASTEXITCODE -ne 0) { throw "PostgreSQL is unavailable on port 5434." }
$busy = Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | Where-Object { $_.LocalPort -in @(3000,8000) }
if ($busy) { $busy | Format-Table LocalAddress,LocalPort,OwningProcess; throw "Port 3000 or 8000 is already occupied." }
Start-Process powershell.exe -ArgumentList @('-NoExit','-ExecutionPolicy','Bypass','-File',"`"$Root\scripts\start_backend.ps1`"")
Start-Sleep -Seconds 3
Start-Process powershell.exe -ArgumentList @('-NoExit','-ExecutionPolicy','Bypass','-File',"`"$Root\scripts\start_frontend.ps1`"")
Start-Sleep -Seconds 4
Start-Process "http://localhost:3000"
Write-Host "AI for Google Drive started." -ForegroundColor Green
Write-Host "Web: http://localhost:3000" -ForegroundColor Cyan
Write-Host "API: http://localhost:8000/docs" -ForegroundColor Cyan
