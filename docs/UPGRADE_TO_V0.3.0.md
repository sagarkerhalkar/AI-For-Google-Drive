# Upgrade the working Windows installation to v0.3.0

This upgrade preserves:

- PostgreSQL service `PostgreSQL18-AIDrive-5434`
- Database `ai_for_google_drive`
- Existing administrator account
- Existing users and audit records
- Local Google OAuth Client ID and Client Secret
- Encrypted Google OAuth tokens in PostgreSQL
- Connected Google account

## 1. Extract the release

Extract to:

```text
D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.3.0
```

Keep the existing `v0.2.0` folder until the new version is verified.

## 2. Stop the old web and API processes

```powershell
cd "D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.2.0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\scripts\stop_all.ps1"
```

Do not stop `PostgreSQL18-AIDrive-5434`.

## 3. Run the upgrade

```powershell
cd "D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.3.0"
Set-ExecutionPolicy -Scope Process Bypass -Force
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\scripts\upgrade_to_v0.3.0.ps1"
```

The script copies the existing `.env` from v0.2.0, updates `APP_VERSION`, creates a new virtual environment, installs packages, applies migrations, runs tests, and builds the frontend.

## 4. Start v0.3.0

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\scripts\start_all.ps1"
```

Open `http://localhost:3000`, sign in, and select **Drive Search**.

## 5. Acceptance test

Search for a known filename. Then test:

- PDF filter
- Folder filter
- Modified-date filter
- Shared with me only
- Load more results, when available

No Drive file is modified by these tests.
