# AI for Google Drive

**Version:** 0.3.4  
**Stage:** Runnable permission-aware Drive inventory/search, export, governance and metadata-aware AI assistant  
**Repository:** `sagarkerhalkar/AI-For-Google-Drive`

AI for Google Drive is a secure multi-organisation SaaS platform for Google Workspace discovery, inventory, AI-assisted knowledge access, analytics, audit, branding, and future two-step-verified Drive actions.

## v0.3.4 highlights

- Fixed Google Drive `fullText` search failures caused by unsupported server-side sorting.
- Smart search now uses a precise two-stage strategy: filename matches first, indexed-content fallback only when no filename match exists.
- Multi-word searches require all meaningful words instead of returning unrelated OR matches.
- Search errors no longer leave stale previous results on screen.
- Search results disclose whether they came from filename matching or indexed-content fallback and whether requested sorting was applied.
- Universal AI now performs real permission-aware Drive metadata work instead of returning only placeholder text.
- AI can find videos, images, PDFs and other files, count active file types from the synchronized footprint, identify owners, show created/uploaded times and return clickable Drive results.
- English, Hindi and Hinglish examples such as `Miya Nasruddin ka video khojo`, `Drive me kitne video hain?`, and `iska owner kaun hai?` are supported.
- AI result cards include type, owner, created/uploaded time and Drive link.
- Content reading and page/timestamp summaries remain intentionally blocked until content-access scopes and extraction are delivered in v0.4.x.

## Runnable capabilities

- FastAPI backend on `127.0.0.1:8000`
- React/Vite frontend on `127.0.0.1:3000`
- Isolated PostgreSQL 18 on `127.0.0.1:5434`
- Multi-organisation user foundation, roles and custom permissions
- Administrator login, password management and user administration
- Encrypted Google OAuth token storage and one-time consent reuse
- Permission-aware Drive metadata inventory and recent items
- Created/uploaded time, modified time, owner, last modifier, sharing state, size, Trash and Drive links
- Search by name and Google indexed text, file type, created/modified ranges and ownership/sharing filters
- Excel, PDF and CSV exports
- Organisation branding and administrator-controlled logo
- English/Hindi/Hinglish universal AI, real Drive metadata search, counts and owner lookup
- Future-scoped removal/Trash/access-loss footprint ledger
- Audit records and native Windows diagnostics

## Locked port policy

The project never uses occupied/reserved ports `80`, `8080`, `2277`, `2278`, `5433`, or `9000`.

| Service | Address |
|---|---|
| Web UI | `http://localhost:3000` |
| API | `http://localhost:8000` |
| API docs | `http://localhost:8000/docs` |
| PostgreSQL | `127.0.0.1:5434` |

## Upgrade from v0.3.3

Extract v0.3.4 beside the previous folder, stop the old app, then run:

```powershell
cd "D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.3.4"
Set-ExecutionPolicy -Scope Process Bypass -Force
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\scripts\upgrade_to_v0.3.4.ps1"
```

The upgrade preserves `.env`, OAuth credentials/tokens, PostgreSQL data, users, branding, audit records and Drive ledger data. It runs migrations, static checks, measured backend coverage, release tests, frontend build and Chromium desktop/Android browser smoke tests.

Start:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\scripts\start_all.ps1"
```

Open `http://localhost:3000`.

## Search usage

- Leave search text blank to list all permitted items.
- `all data` and equivalent supported phrases are treated as “list everything”, not literal keywords.
- Use either **Shared with me** or **Owned by me**, not both.
- Initial results load 25 at a time; use **Load more** for the next page.
- Large Excel/PDF/CSV reports may take time because Google Drive data is paginated. Apply a date or file-type filter for faster output.
- Smart mode searches filenames first and falls back to Google indexed content only when required. Indexed-content fallback uses relevance order because Google does not support `orderBy` with `fullText` queries.

## AI metadata assistant usage

The AI assistant now executes real read-only Drive metadata requests. Examples:

- `Miya Nasruddin ka video khojo`
- `Drive me total kitne videos hain?`
- `TAPU mam ki images dikhao`
- `Accounts Dissolution of Partnership Firm.mp4 ka owner kaun hai?`
- `Show PDFs created this week`

It returns permission-aware matches with owner, created/uploaded time and Drive links. It does not yet claim to read the contents of PDFs or videos. Content extraction, OCR, transcripts, summaries and page/timestamp citations remain scheduled for v0.4.x.

## Quality and engineering policy

Read:

- `REQUIREMENTS.md`
- `docs/ENGINEERING_GUARDRAILS.md`
- `docs/REQUIREMENT_TRACEABILITY.md`
- `TEST_REPORT.md`

The long-term target is 100% executable-line and branch coverage. v0.3.4 measures and reports current coverage honestly; it does not falsely claim 100%.

## GitHub publishing

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\scripts\publish_to_github.ps1"
```

The publisher tries `main`. If direct push is blocked, it safely creates/pushes `release/v0.3.4` and can open a pull request when GitHub CLI is installed. It never force-pushes a protected branch.

## Not yet implemented

- Full PDF/Docs/Sheets/Slides/OCR/audio/video content extraction and semantic indexing
- Grounded AI summaries with page/slide/sheet/timestamp citations
- Explicitly confirmed public internet search
- Two-step verification and approvals for every Drive mutation
- Production background export jobs and scheduled reports
- Full 100% line/branch coverage

These remain locked requirements and are scheduled incrementally rather than falsely presented as complete.
