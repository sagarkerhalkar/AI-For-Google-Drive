# Install AI for Google Drive v0.2.1 now

Prerequisite already completed: Windows service `PostgreSQL18-AIDrive-5434` is running and database `ai_for_google_drive` exists.

1. Extract the v0.2.1 ZIP to `D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.2.1`.
2. Open PowerShell as Administrator.
3. Run:

```powershell
cd "D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.2.1"
Set-ExecutionPolicy -Scope Process Bypass -Force
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\scripts\setup_native_windows.ps1"
```

4. Enter the password of PostgreSQL user `ai_drive_app` when requested.
5. Enter the first administrator email, name, organisation, and a strong login password.
6. After all tests pass, start the application:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\scripts\start_all.ps1"
```

7. Browse to `http://localhost:3000`.

Google Drive connection is configured after local login is verified.
