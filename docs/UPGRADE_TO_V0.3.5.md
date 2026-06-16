# Upgrade to v0.3.5

This upgrade adds multilingual semantic search and a premium responsive SaaS design system. It preserves the existing PostgreSQL database, users, encrypted Google OAuth tokens, branding, audit history, and removal footprint.

## Before upgrading

1. Keep PostgreSQL service `PostgreSQL18-AIDrive-5434` running.
2. Stop the currently running v0.3.4 web and API processes.
3. Extract v0.3.5 to:

```text
D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.3.5
```

## Upgrade command

```powershell
cd "D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.3.5"
Set-ExecutionPolicy -Scope Process Bypass -Force
powershell.exe -NoProfile -ExecutionPolicy Bypass `
  -File ".\scripts\upgrade_to_v0.3.5.ps1" `
  -PreviousRoot "D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.3.4"
```

When Playwright browser installation is temporarily unavailable, use `-SkipBrowserSmoke`; CI still retains the configured Chromium, Firefox, WebKit, Android, iPhone, and iPad projects.

## Start

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\scripts\start_all.ps1"
```

Open `http://localhost:3000`.

## Acceptance checks

- Ask in English, Hindi, Hinglish, Marathi, and Sanskrit.
- Search for `Kabir dohe`, `कबीर के दोहे`, `Miya Nasruddin`, and `मियाँ नसरुद्दीन`.
- Confirm result cards show category/subject/topic/grade/language chips when recognised.
- Check desktop, narrow mobile, browser zoom, keyboard focus, and reduced-motion mode.
- Confirm the administrator logo, product name, tagline, creator attribution, and accent colour remain unchanged.
