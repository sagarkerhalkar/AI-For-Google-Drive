# Upgrade to v0.4.1 after the v0.4.0 Ruff failure

The migration shown in the failed output completed successfully. Do not delete the database and do not roll back PostgreSQL.

## 1. Extract
Extract the release to:

`D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.4.1`

## 2. Keep ports 3000 and 8000 stopped
The failed upgrade did not start the application. If necessary, run the v0.4.0 stop script.

## 3. Run the corrected upgrade

```powershell
cd "D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.4.1"
Set-ExecutionPolicy -Scope Process Bypass -Force
powershell.exe -NoProfile -ExecutionPolicy Bypass `
  -File ".\scripts\upgrade_to_v0.4.1.ps1" `
  -PreviousRoot "D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.4.0" `
  -SkipBrowserSmoke
```

Alembic will report the database at head; it will not recreate migration 0003.

## 4. Start

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\scripts\start_all.ps1"
```

Open `http://localhost:3000`.
