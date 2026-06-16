# Architecture Baseline

Version: 0.3.4

## Design principles

- Multi-tenant by construction
- Least privilege and deny by default
- Permission-aware retrieval before AI processing
- Human preview and separate verification before mutation
- Idempotent, observable, recoverable services
- No unsafe execution of Drive content
- Responsive and accessible user experience across supported platforms
- Measurable quality gates, requirement traceability, and incremental source releases

## Current runtime

- React/Vite browser client on `127.0.0.1:3000`
- FastAPI/SQLAlchemy API on `127.0.0.1:8000`
- PostgreSQL 18 cluster on `127.0.0.1:5434`
- Google OAuth web flow with encrypted access/refresh tokens
- Google Drive metadata/search connector
- Drive ledger for future removal/Trash/access-loss tracking
- Excel/PDF/CSV report generation

Docker remains optional. Windows native deployment is primary; Linux/macOS builds and browser clients are verified through CI.

## Drive search flow

1. Browser validates mutually exclusive ownership filters and requests 25 initial results.
2. API checks `google.files.view` and selects only the current user’s Google connection.
3. Natural search text is normalised. Match-all phrases become an unfiltered permitted listing. Common English/Hindi/Hinglish filler words are removed.
4. Smart mode first requires all meaningful terms in the filename. This gives precise, sortable results and avoids unrelated OR matches.
5. Only when filename search returns no result does the API run Google indexed-content fallback. Because Google rejects `orderBy` with `fullText`, fallback omits server-side sorting and reports relevance-order behaviour to the UI.
6. Strategy-prefixed page tokens preserve correct pagination for name and indexed-content searches.
7. The Drive request remains metadata-only and read-only.
8. Access tokens are refreshed automatically when expired.
9. Google failures are parsed into safe actionable errors without exposing secrets.
10. Returned files are recorded in the ledger using one bulk existing-record query rather than one database query per file.
11. An audit event records filter metadata and result count without storing the user’s query text.

## Metadata AI flow

1. The AI route detects English, Hindi or Hinglish and classifies greetings, profile questions, examples, file search, file-type count, owner lookup and content-summary intent.
2. Drive metadata intents use only the signed-in user’s Google connection and permissions.
3. File search reuses the same precise filename-first/indexed-content-fallback service as Drive Search.
4. Counts use the synchronized local Drive footprint when available for fast responses; otherwise the application pages permitted metadata live.
5. Responses return structured Drive items for clickable UI cards with owner and created/uploaded time.
6. Requests asking what a PDF/video contains are labelled `drive_content_pending`; the system shows matching metadata but does not claim content understanding before v0.4.x extraction and citation support.

## Export flow

Excel, PDF and CSV exports page through permitted Drive data. HTTP connection reuse and bulk ledger recording reduce overhead. Background report jobs, persisted progress, resume and scheduled delivery remain planned for large-scale production use.

## Tenant isolation

- Organisation ID on tenant-owned records
- User-owned Google connection selection
- Organisation-scoped queries and permissions
- Encrypted secrets
- Tenant-aware cache/index design for future services
- Negative tenant and role tests required in CI

## Future services

- PostgreSQL-backed job worker and scheduler
- Content extraction/OCR/transcription pipeline
- Permission-aware full-text/vector index
- AI orchestration with file/page/timestamp citations
- Analytics/query builder and scheduled reports
- Action preview, approval, second verification and execution adapters
- Drive Activity and Workspace audit ingestion

## Engineering control plane

- Windows, Ubuntu and macOS CI matrices
- Python compile, pytest and coverage evidence
- TypeScript and production build validation
- Playwright Chromium/Firefox/WebKit plus Android/iPhone/iPad projects
- Ruff, dependency audit, CodeQL and Dependabot
- Requirement traceability validation
- Tag-driven release ZIP/checksum workflow
