# Changelog

## [0.4.1] - 2026-06-16

### Fixed
- Removed unused imports reported by Ruff in the AI and content-intelligence routes/services.
- Replaced all one-line conditional statements rejected as E701 with explicit multi-line blocks.
- Added a dedicated v0.4.1 upgrade path for systems where migration `0003_content_intelligence` completed before static analysis stopped v0.4.0.

### Evidence
- Ruff static analysis: passed.
- Backend tests: 44 passed.
- Backend coverage: 70.33% in the artifact Linux validation; 60% gate passed.
- Frontend TypeScript/Vite production build: passed.
- Release-integrity and requirement-traceability gates: passed.

## [0.4.0] - 2026-06-16

### Added
- Natural-language month/year query planning and AI-triggered exports.
- Multiscript phonetic ledger fallback for Roman Hindi and Devanagari titles.
- Content index migration `0003_content_intelligence`.
- On-demand extraction for PDF, Docs, Sheets, Slides, DOCX, XLSX, PPTX, text, CSV and JSON.
- Page/slide/sheet/row citations and extractive content answers.
- Real category, subject, topic, language and month analytics.
- One-time read-only content scope upgrade workflow.

### Quality
- 44 backend tests passed.
- 70.82% measured backend coverage; 60% gate passed.
- Frontend TypeScript and production build passed.

## [0.3.5] - 2026-06-16

### Added
- Multilingual query detection and controlled cross-script search aliases for English, Hindi, Hinglish, Marathi, and Sanskrit.
- Automatic file intelligence metadata: category, subject, topic, subtopic, grade, language, and tags.
- Premium SaaS design system with compact hierarchy, ambient depth, refined navigation, semantic chips, upgraded AI result cards, and mobile bottom navigation.
- Multilingual regression tests covering Devanagari, transliteration, subject classification, grade extraction, and metadata preservation.

### Changed
- AI search responses now expose semantic context without claiming unsupported content reading.
- Drive result tables show classification context alongside owner, created/uploaded time, sharing, and size.

### Evidence
- Backend tests: 37 passed.
- Frontend TypeScript and production build passed.
- Release-integrity and requirement-traceability gates included.

## [0.3.4] - 2026-06-16

### Fixed
- Removed the Google Drive `403` failure caused by sending `orderBy` with `fullText` queries.
- Replaced broad OR matching with precise all-term filename matching to stop irrelevant results.
- Added filename-first, indexed-content-fallback search with encoded pagination strategy.
- Cleared stale results when a new search fails.
- Added clear search-strategy and sorting-status messages in the UI.

### Added
- Real permission-aware AI metadata search for English, Hindi and Hinglish requests.
- AI file-type counts using the synchronized Drive footprint when available.
- AI owner lookup, created/uploaded time reporting and clickable Drive result cards.
- Suggested AI prompts for video, image, PDF, owner and count requests.
- Explicit content-access boundary: metadata results are not misrepresented as file-content summaries.

### Evidence
- Backend tests include search strategy, Google sorting compatibility, Hinglish intent parsing, real result rendering, owner lookup and footprint counts.
- Frontend TypeScript and production build pass.

## [0.3.3] - 2026-06-16

### Fixed
- Added coverage regression tests for CLI, authentication, password changes, password reset and AI profile updates.
- Raised measured backend coverage from 57.73% on the user's Windows run to 68%+ while preserving the 60% blocking gate.
- Fixed password reset comparison for databases/drivers that return timezone-naive timestamps.
- Added a resumable v0.3.2 coverage repair script so failed upgrades can continue without reinstalling everything.

### Evidence
- Backend: 23 passed; coverage 68.12% in artifact validation.
- Existing search, export, platform, CI/CD and locked requirements remain unchanged.

## [0.3.2] - 2026-06-16

### Added
- Permanent cross-platform, debugging, CI/CD, coverage, requirement-traceability and GitHub source-sync guardrails.
- Windows, Ubuntu and macOS backend/frontend CI matrices.
- Playwright Chromium, Firefox, WebKit, Android, iPhone and iPad projects.
- Tag-driven release ZIP and SHA-256 workflow.
- Safe branch fallback and pull-request support in the GitHub publisher.

### Fixed
- Replaced per-file Drive ledger lookups with a bulk lookup to remove the N+1 search/export bottleneck.
- Natural sentence-style search now ignores common English/Hindi/Hinglish filler words and OR-matches useful terms.
- `all data`, `all files`, `everything` and supported Hindi/Hinglish equivalents now list all permitted items.
- Shared-with-me and owned-by-me filters can no longer be selected together.
- Parsed Google 401/403/rate-limit errors now provide safe recovery instructions instead of raw request details.
- Initial search page reduced to 25 items with timeout and progress messaging.
- Multi-page exports reuse one HTTP client connection.

### Verified
- Backend tests and coverage gate.
- Release-integrity and requirement-traceability tests.
- Ruff/static compilation checks.
- Frontend TypeScript and production build.
- Playwright responsive journeys.

## [0.3.0] - 2026-06-16

### Added
- Functional permission-aware Drive Search page and API.
- Search by file/folder name or Google Drive indexed text.
- File-type filters for folders, PDFs, documents, sheets, presentations, images, videos, audio, and archives.
- Modified-date, shared-with-me, sorting, and pagination controls.
- My Drive and Shared Drive compatible search request parameters.
- Search result metadata including owner, modified time, size, and sharing state.
- Working sidebar navigation for Overview, Drive Search, Users, and Analytics.
- Native Windows upgrade script that preserves the existing `.env`, database, administrator, and OAuth connection.

### Security
- Drive Search remains read-only and permission-bound to the connected Google account.
- Search audit records exclude query text and store only query presence, length, filter selections, and result count.
- File-changing actions and internet search remain disabled.

### Verified
- Google OAuth connection succeeded for `itmanager@nexttoppers.com`.
- Recent Drive metadata loaded successfully in the dashboard.
- Backend tests: 6 passed.
- Release-integrity tests: 13 passed.
- Frontend production build passed.

## [0.3.3] - 2026-06-16

### Fixed
- Added coverage regression tests for CLI, authentication, password changes, password reset and AI profile updates.
- Raised measured backend coverage from 57.73% on the user's Windows run to 68%+ while preserving the 60% blocking gate.
- Fixed password reset comparison for databases/drivers that return timezone-naive timestamps.
- Added a resumable v0.3.2 coverage repair script so failed upgrades can continue without reinstalling everything.

### Evidence
- Backend: 23 passed; coverage 68.12% in artifact validation.
- Existing search, export, platform, CI/CD and locked requirements remain unchanged.

## [0.2.7] - 2026-06-15

### Fixed
- Fixed Google OAuth configuration validation on Windows PowerShell.
- Replaced fragile multiline `python -c` validation with the existing `app.cli google-config-status` command.
- Confirmed that credentials already saved to `.env` do not need to be entered again after the validation-only failure.

### Security
- OAuth Client ID and Client Secret remain local-only and are never printed by the validation command.


## [0.2.6] - 2026-06-15

### Added
- Recorded successful creation of the Google OAuth web client for project `rosy-petal-499513-a0`.
- Added the secure local credential-configuration step for the working Windows installation.
- Added explicit guidance never to paste the OAuth client secret into chat, screenshots, Git, or project documentation.

### Changed
- Updated `configure_google_oauth.ps1` to stamp runtime configuration as version `0.2.6`.

## 0.2.5 - 2026-06-15

### Added
- Recorded successful Google Auth Platform configuration for project `rosy-petal-499513-a0`.
- Recorded Internal audience for the `nexttoppers.com` Google Workspace organisation.
- Replaced the rejected OAuth app name `AI for Google Drive` with the accepted name `Next Toppers AI Workspace`.
- Set OAuth client creation as the next controlled setup step.

### Fixed
- Corrected OAuth documentation so it no longer recommends a Google brand name in the consent-screen app name.

## 0.2.4 - 2026-06-15

### Added
- Recorded successful Google Drive API enablement for project `rosy-petal-499513-a0`.
- Updated the project resource status so Google Auth Platform configuration is the next controlled step.
- Added project-specific Branding, Audience, and Data Access navigation links to the OAuth guide.

## 0.2.3 - 2026-06-15

### Added
- Recorded the confirmed Google Cloud project `rosy-petal-499513-a0`.
- Recorded Google Workspace organisation `nexttoppers.com`.
- Added project-aware Google Drive API enable link.
- Added Google Cloud project fields to runtime configuration and status output.
- Updated project resource documentation for the completed project-creation step.


## 0.2.1 - 2026-06-15

### Added
- First runnable FastAPI backend and React frontend.
- Native Windows setup, start, stop, and verification scripts.
- PostgreSQL 5434 connection and Alembic migration.
- Multi-organisation user foundation.
- Administrator login and user management.
- JWT authentication, scrypt password hashing, reset-token flow, and audit events.
- Google OAuth metadata-only connection foundation with encrypted token storage.
- Recent Drive file listing after OAuth configuration.
- Automated backend tests and frontend build validation.

### Security
- Maintained reserved ports `80`, `8080`, `2277`, `2278`, `5433`, and `9000`.
- No Drive mutation endpoints are included before two-step verification exists.
- Internet search remains disabled.