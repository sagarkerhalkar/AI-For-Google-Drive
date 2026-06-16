$Pg = & "C:\Program Files\PostgreSQL\18\bin\pg_isready.exe" -h 127.0.0.1 -p 5434 -d ai_for_google_drive
Write-Host $Pg
try { $health = Invoke-RestMethod "http://127.0.0.1:8000/health" -TimeoutSec 5; $health | ConvertTo-Json }
catch { Write-Warning "API is not running on port 8000." }
try { $web = Invoke-WebRequest "http://127.0.0.1:3000" -UseBasicParsing -TimeoutSec 5; Write-Host "Web status: $($web.StatusCode)" }
catch { Write-Warning "Web UI is not running on port 3000." }
