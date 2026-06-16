# Upgrade to v0.3.2

## What is preserved

- `.env` and local secrets
- Google OAuth Client ID/secret and encrypted tokens
- PostgreSQL database on port 5434
- organisation, administrator and users
- branding and logo
- audit events and Drive ledger

## Procedure

1. Keep v0.3.1 as rollback source backup.
2. Extract v0.3.2 to `D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.3.2`.
3. Stop v0.3.1; do not stop PostgreSQL 5434.
4. Run as Administrator:

```powershell
cd "D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.3.2"
Set-ExecutionPolicy -Scope Process Bypass -Force
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\scripts\upgrade_to_v0.3.2.ps1"
```

The script runs dependency installation, migrations, compile/static checks, measured coverage, backend/release tests, frontend build and Chromium desktop/Android smoke tests.

5. Start v0.3.2:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\scripts\start_all.ps1"
```

6. Verify search with no text, `all data`, a known filename, Shared with me, Owned by me, and one export format.

## Rollback

Stop v0.3.2 and start v0.3.1 only when no incompatible migration has been introduced. v0.3.2 has no new database migration. Keep the v0.3.2 source and logs for diagnostics.
