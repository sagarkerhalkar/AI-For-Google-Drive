# Upgrade to v0.3.3

1. Keep PostgreSQL service `PostgreSQL18-AIDrive-5434` running.
2. Stop the old application on ports 3000 and 8000.
3. Extract v0.3.3 beside v0.3.2.
4. Run:

```powershell
cd "D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.3.3"
Set-ExecutionPolicy -Scope Process Bypass -Force
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\scripts\upgrade_to_v0.3.3.ps1"
```

5. Start:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\scripts\start_all.ps1"
```

The script copies `.env` from v0.3.2 and does not modify PostgreSQL on port 5433.
