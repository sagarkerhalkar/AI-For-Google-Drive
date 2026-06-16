# AI for Google Drive

**Version:** 0.4.1  
**Stage:** Runnable permission-aware Drive inventory/search, export, governance and metadata-aware AI assistant  
**Repository:** `sagarkerhalkar/AI-For-Google-Drive`

AI for Google Drive is a secure multi-organisation SaaS platform for Google Workspace discovery, inventory, AI-assisted knowledge access, analytics, audit, branding, and future two-step-verified Drive actions.

## v0.4.1 lint-safe content-intelligence patch


- Fixes the Windows upgrade blocker caused by 29 Ruff F401/E701 findings in the new content-intelligence modules.
- Removes unused imports and expands one-line conditionals into lint-compliant, reviewable blocks.
- Preserves migration `0003_content_intelligence`; rerunning the upgrade is safe because Alembic is idempotent at `head`.
- Re-runs static analysis, backend coverage, frontend build, dependency audit, release-integrity and requirement-traceability gates.
- Natural-language query planner understands Roman Hindi/Hinglish, Hindi, Marathi, Sanskrit and English.
- Month/year requests such as `July 2025 ka sara data` become exact created-date filters.
- AI can return an authenticated Excel/PDF/CSV download action from the same chat request.
- Multiscript phonetic fallback searches the local Drive ledger when Google filename/full-text search misses a transliterated title.
- Supported PDFs, Google Docs, Sheets, Slides, DOCX, XLSX, PPTX, text, CSV and JSON can be indexed on demand.
- Content index stores page, slide, sheet and row structures for cited answers.
- Analytics now shows real category, subject, topic, language and month buckets instead of a placeholder roadmap.
- Existing metadata-only connections require one deliberate reconnect because content reading adds `drive.readonly`; the new permission is then reused automatically.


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
- English/Hindi/Hinglish/Marathi/Sanskrit universal AI, real Drive metadata search, counts and owner lookup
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

## Upgrade from the stopped v0.4.0 attempt

The v0.4.0 migration already completed before Ruff stopped the script. Extract v0.4.1 beside v0.4.0 and run:

```powershell
cd "D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.4.1"
Set-ExecutionPolicy -Scope Process Bypass -Force
powershell.exe -NoProfile -ExecutionPolicy Bypass `
    -File ".\scripts\upgrade_to_v0.4.1.ps1" `
    -PreviousRoot "D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.4.0" `
    -SkipBrowserSmoke
```

The upgrade preserves `.env`, OAuth credentials/tokens, PostgreSQL data, users, branding, audit records and Drive ledger data. `alembic upgrade head` detects that migration `0003_content_intelligence` is already applied and does not recreate it.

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
- `मियाँ नसरुद्दीन का वीडियो खोजो`
- `मला मराठी कविता दाखवा`
- `संस्कृत श्लोकाः दर्शय`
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

The long-term target is 100% executable-line and branch coverage. v0.4.1 measures and reports current coverage honestly; it does not falsely claim 100%.

## GitHub publishing

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\scripts\publish_to_github.ps1"
```

The publisher tries `main`. If direct push is blocked, it safely creates/pushes `release/v0.4.1` and can open a pull request when GitHub CLI is installed. It never force-pushes a protected branch.

## Not yet implemented

- OCR for scanned PDFs/images and audio/video transcription
- Provider-neutral generative summaries beyond the current grounded extractive answers
- Explicitly confirmed public internet search
- Two-step verification and approvals for every Drive mutation
- Production background export jobs and scheduled reports
- Full 100% line/branch coverage

These remain locked requirements and are scheduled incrementally rather than falsely presented as complete.
