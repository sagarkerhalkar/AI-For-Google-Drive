# Requirement-to-Test Traceability

Version: 0.4.1

This register links mandatory engineering and product requirements to implementation evidence and automated tests. `planned` means the locked requirement remains mandatory but is not falsely represented as complete.

| ID | Requirement | Status | Implementation evidence | Automated evidence |
|---|---|---|---|---|
| ENG-PLATFORM-001 | Responsive supported mobile/tablet/laptop/desktop layouts | implemented | `frontend/src/styles.css`, `docs/PLATFORM_SUPPORT.md` | `frontend/tests/e2e/responsive.spec.ts` |
| ENG-BROWSER-001 | Chrome/Edge, Firefox, Safari engine coverage | implemented in CI matrix | `frontend/playwright.config.ts` | Playwright Chromium, Firefox, WebKit projects |
| ENG-OS-001 | Windows, Linux, macOS build/test coverage | implemented in CI matrix | `.github/workflows/ci.yml` | backend/frontend matrix jobs |
| ENG-DEBUG-001 | Secret-safe reproducible diagnostics | implemented | `scripts/diagnose_native_windows.ps1`, `docs/DEBUGGING.md` | release-integrity tests |
| ENG-CICD-001 | CI/CD, static analysis, dependency audit | implemented | `.github/workflows/ci.yml`, `codeql.yml`, Dependabot | GitHub Actions jobs |
| ENG-COVERAGE-001 | Measure line coverage and move toward 100% | implemented as measured gate; target not yet reached | CI coverage command and `TEST_REPORT.md` | pytest-cov report |
| ENG-TRACE-001 | Every locked requirement has traceability evidence | implemented | `config/requirement_traceability.json` | `scripts/verify_requirement_traceability.py` |
| ENG-GIT-001 | Push each approved release; branch/PR fallback authorised | implemented tooling; connector access dependent | `scripts/publish_to_github.ps1` | release-integrity tests |
| DRIVE-SEARCH-001 | Fast, permission-aware Drive search | implemented and optimised | `backend/app/services/google.py` | `test_drive_search.py` |
| DRIVE-SEARCH-002 | English/Hindi/Hinglish sentence-style terms | implemented for metadata search; semantic content AI planned | filler removal and precise all-term matching | Hinglish query regression tests |
| DRIVE-SEARCH-003 | “all data” means list permitted Drive items | implemented | query normalisation | match-all regression test |
| DRIVE-FILTER-001 | Shared-with-me and owned-by-me filters behave safely | implemented | frontend mutual exclusion and API validation | API 422 regression test |
| DRIVE-EXPORT-001 | Excel/PDF/CSV export | implemented; background job optimisation planned | export endpoint | release-integrity tests |
| DRIVE-PERF-001 | Avoid N+1 ledger writes during search/export | implemented | bulk ledger lookup | service regression coverage |
| DRIVE-ERROR-001 | Actionable Google 401/403/rate-limit errors | implemented | `GoogleDriveAPIError` | error-message regression test |
| DRIVE-SEARCH-004 | Filename-first search with indexed-content fallback | implemented | staged query strategy and encoded page tokens | search-strategy regression tests |
| DRIVE-SEARCH-005 | Never combine unsupported fullText sorting | implemented | omit/retry `orderBy` and disclose relevance order | Google compatibility regression tests |
| AI-METADATA-001 | AI finds files, counts types and returns created/owner metadata | implemented | `services/ai_drive.py`, AI route | metadata AI tests |
| AI-METADATA-002 | AI returns clickable permission-aware Drive results | implemented | structured AI response and result cards | backend and release-integrity tests |
| AI-BOUNDARY-001 | AI never pretends metadata is content understanding | implemented | explicit content-pending answer/source | boundary regression tests |
| AI-CONTENT-001 | Permission-aware summaries with page/timestamp citations | planned v0.4.x | roadmap | capability remains unavailable rather than falsely simulated |
| ACTION-VERIFY-001 | Two-step verification for Drive mutations | planned | locked requirements | no mutation endpoint exposed |
| AI-LANG-001 | English/Hindi/Hinglish/Marathi/Sanskrit and cross-script search | implemented | `services/multilingual.py`, AI route | multilingual and AI metadata tests |
| AI-SEMANTIC-001 | Category, subject, topic, subtopic, grade, language and tags | implemented | semantic enrichment pipeline and result chips | multilingual and release-integrity tests |
| UX-SAAS-001 | Premium compact global SaaS design system | implemented foundation | `frontend/src/styles.css`, `App.tsx` | responsive E2E and release-integrity tests |
| UX-ACCESS-001 | Keyboard focus, reduced motion and responsive device support | implemented foundation | CSS media queries and focus states | Playwright responsive/reduced-motion tests |
