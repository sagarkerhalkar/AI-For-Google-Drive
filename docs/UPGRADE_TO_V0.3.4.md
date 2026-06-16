# Upgrade to v0.3.4

This upgrade fixes inaccurate/failed Drive search and replaces placeholder AI metadata responses with real permission-aware search, count and owner lookup.

## Preserved data

The upgrade copies the existing `.env` from v0.3.3 and keeps:

- Google OAuth Client ID/secret and encrypted refresh-token connection
- administrator and users
- PostgreSQL database on port 5434
- branding/logo
- audit logs
- removal footprint and tracking cursor

It does not touch the other PostgreSQL service on port 5433 or reserved ports 80, 8080, 2277, 2278 and 9000.

## Steps

1. Extract the release to:

```text
D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.3.4
```

2. Stop v0.3.3:

```powershell
cd "D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.3.3"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\scripts\stop_all.ps1"
```

3. Run the upgrade in Administrator PowerShell:

```powershell
cd "D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.3.4"
Set-ExecutionPolicy -Scope Process Bypass -Force
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\scripts\upgrade_to_v0.3.4.ps1"
```

For a first quick upgrade when Playwright browser download is blocked by the network, use:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\scripts\upgrade_to_v0.3.4.ps1" -SkipBrowserSmoke
```

This skips only the local Playwright smoke run; backend tests, coverage, static checks, frontend build, dependency audit, release tests and traceability still run. Browser/mobile tests remain mandatory in CI.

4. Start v0.3.4:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\scripts\start_all.ps1"
```

5. Open `http://localhost:3000`.

## Acceptance checks

### Drive Search

- Search `miya nasruddin` using Smart mode.
- Confirm unrelated files are not displayed.
- Confirm no 403 sorting error is displayed.
- Search a phrase known only inside indexed Drive content and confirm the message says indexed-content fallback/relevance order.
- Trigger an invalid/failed search and confirm previous results are cleared.

### AI Assistant

Test:

```text
miya nasruddin ka video khojo
drive me kitne video hi total
tapu mam ki image search karo
Accounts Dissolution of Partnership Firm.mp4 iska owner kon hi
example bataiye kya search kar sakte ho
```

The assistant should return real Drive metadata, counts, owners or clickable results rather than the old generic placeholder response.
