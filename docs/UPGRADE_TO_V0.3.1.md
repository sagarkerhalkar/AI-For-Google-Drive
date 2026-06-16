# Upgrade to v0.3.1

1. Keep the working v0.3.0 folder as rollback backup.
2. Extract v0.3.1 to `D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.3.1`.
3. Stop only the old web/API processes.
4. Keep `PostgreSQL18-AIDrive-5434` running.
5. Run:

```powershell
cd "D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.3.1"
Set-ExecutionPolicy -Scope Process Bypass -Force
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\scripts\upgrade_to_v0.3.1.ps1"
```

The script copies `.env`, installs dependencies, applies migration `0002_governance`, runs tests and builds the frontend.

Start with `scripts\start_all.ps1`. Roll back by stopping v0.3.1 and starting v0.3.0; do not downgrade the database unless a tested database backup is available.
