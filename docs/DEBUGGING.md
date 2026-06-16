# Debugging and Diagnostic Policy

Version: 0.4.1

## Safe diagnostic command

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\scripts\diagnose_native_windows.ps1"
```

The diagnostic must not print database passwords, JWT secrets, OAuth client secrets, access tokens or refresh tokens.

## Search/export triage

1. Confirm the backend and frontend ports are listening.
2. Confirm `PostgreSQL18-AIDrive-5434` is running.
3. Check `/health` and `/api/v1/google/status`.
4. Clear contradictory filters: “Shared with me” and “Owned by me” cannot be active together.
5. Leave the search blank or use `all data` to list permitted items.
6. If Google returns permission 403, use Branding → Reconnect Google / change permissions once.
7. For slow reports, filter by date/type and record the row count and elapsed time.
8. Preserve backend error output after removing secrets.

## Required defect record

Every defect correction records:

- issue and reproduction steps
- observed/expected result
- diagnostic finding and root cause
- affected version/platform/browser
- code change
- regression test
- test evidence
- upgrade/rollback impact

## Database check

```powershell
cd backend
..\.venv\Scripts\python.exe -m alembic current
```

Expected schema head remains the latest migration shipped in source. Never downgrade a production database without a verified backup and rollback plan.
