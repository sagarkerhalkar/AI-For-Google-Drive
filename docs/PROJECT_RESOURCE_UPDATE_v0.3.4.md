# Project Resource Update — v0.3.4

Date: 2026-06-16  
Release: 0.3.4  
Status: Incremental source completed and validated

## User-reported findings

1. Excel/PDF/CSV download works.
2. Drive Search returned unrelated files for multi-word requests such as `miya nasruddin`.
3. Google returned `403` with the detail that sorting is not supported for queries containing `fullText` terms.
4. A failed search left old results visible, which made the screen appear inconsistent.
5. AI Assistant returned generic capability text instead of executing requests such as:
   - `miya nasruddin ka video khojo`
   - `drive me kitne video hi total`
   - `tapu mam ki image search karo`
   - `<filename> iska owner kon hi`

## Root causes

- Search combined every useful word with broad OR conditions, so any single matching word could return an unrelated item.
- `orderBy` was sent even when the generated Google query contained `fullText`, a combination rejected by Google Drive.
- The frontend retained prior results when a new request failed.
- The AI route was an intentionally limited universal-response foundation and did not call the Drive metadata service.

## Code changes

### Search

- Added precise all-term filename matching.
- Added two-stage Smart Search:
  1. filename search with requested sorting;
  2. indexed-content fallback only when no filename result exists.
- Removed unsupported `orderBy` from indexed-content requests.
- Added defensive retry when Google reports the known fullText sorting error.
- Added strategy-prefixed pagination tokens for filename and indexed-content result pages.
- Added result metadata indicating search strategy and whether sorting was applied.
- Cleared stale results before a new search and after failures.
- Added user-visible relevance-order explanation for indexed-content fallback.

### AI Assistant

- Added real permission-aware Drive metadata intents.
- Added English/Hindi/Hinglish parsing for search, count, owner, examples and content-summary requests.
- Added file-type detection for video, image, PDF, document, sheet, presentation, audio and folder.
- Added active file-type counts from the synchronized Drive footprint.
- Added owner lookup and created/uploaded time reporting.
- Added structured result cards with Drive links.
- Added clickable example prompts.
- Added an explicit boundary: matching metadata can be shown now, but file-content reading and page/timestamp summaries remain a v0.4.x feature.

## Security and privacy

- AI metadata operations use only the signed-in user’s Google connection.
- Existing application and Google permissions remain enforced.
- Search audit continues to store query presence/length and filters, not the query text.
- No new Drive mutation or public-internet search capability was added.
- OAuth tokens remain encrypted and are not written to project resources.

## Test evidence

- Backend tests: 33 passed.
- Measured backend line coverage: 71.08%.
- Ruff/static analysis: passed.
- Python compilation: passed.
- Frontend TypeScript and production build: passed.
- npm high-severity audit: 0 vulnerabilities.
- Release-integrity tests: 22 passed.
- Requirement traceability: 22 requirements verified.
- Playwright Chromium download could not run in the artifact environment because its external download hosts returned DNS `EAI_AGAIN`; the tests and Windows/CI execution remain configured and no false pass is claimed.

## Database and deployment impact

- No new database migration.
- Existing `.env`, users, OAuth connection, encrypted tokens, branding, audit logs, PostgreSQL data and Drive footprint are preserved by `upgrade_to_v0.3.4.ps1`.
- Ports remain unchanged: web 3000, API 8000, PostgreSQL 5434.
- Reserved ports 80, 8080, 2277, 2278, 5433 and 9000 remain untouched.

## Next milestone

v0.4.x remains the permission-aware content AI milestone: Drive scope upgrade, PDF/Docs/Sheets/Slides extraction, OCR, audio/video transcripts, Hindi/Hinglish semantic retrieval, summaries and page/slide/sheet/timestamp citations.
