# Project Resource Update — v0.3.2

Date: 2026-06-16
Release: 0.3.2

## User requirements locked

1. Every release must be optimised for supported mobile, tablet, laptop, desktop, Apple, Windows, Android/iOS, Linux/macOS build targets and current Chrome/Edge/Firefox/Safari engines.
2. Every change must include debugging, CI/CD, line/function/requirement test evidence, security checks and documentation.
3. Every approved incremental source release must be pushed to GitHub when access permits; the maintainer is authorised to create/change a safe branch and open a pull request.
4. Existing product requirements remain mandatory and cannot be ignored.

## Issues reported

- Drive search took too long.
- Download/export took too long.
- Sentence-style search did not behave as expected.
- Selecting Shared with me, Owned by me and Trash produced a Google 403/raw error.

## Diagnostic findings

- Each returned file performed an individual ledger lookup, creating an N+1 database pattern.
- Sentence words were AND-matched, so Hinglish/natural phrases became too restrictive.
- `all data` was treated as literal keywords instead of an inventory request.
- Contradictory ownership filters were allowed simultaneously.
- Raw HTTP errors did not expose a safe actionable Google reason.
- Initial page size of 50 increased perceived latency.

## Code changes

- Bulk ledger lookup/update per result page.
- OR-based useful-term search after English/Hindi/Hinglish stop-word removal.
- Match-all phrase normalisation.
- Mutual exclusion and API rejection for Shared with me + Owned by me.
- Parsed/actionable Google 401/403/rate-limit errors.
- Initial page size reduced to 25 and timeout/recovery messages added.
- HTTP connection reuse during multi-page export.
- Permanent engineering guardrails and requirement traceability register.
- Windows/Ubuntu/macOS CI and Chromium/Firefox/WebKit/mobile Playwright projects.
- Tagged ZIP/checksum release workflow.

## Security

- No OAuth secret/token is logged.
- Drive access remains read-only and permission-aware.
- Search query text remains excluded from audit records.
- No Drive mutation or internet-search bypass was added.

## GitHub status

The connected GitHub API reported repository visibility/admin metadata but returned `403 Resource not accessible by integration` for writes. The local publisher now attempts `main`, safely falls back to `release/v0.3.2`, and can open a pull request with GitHub CLI. No protected branch is force-pushed.

## Test-environment limitation

The artifact container discovered all 18 Playwright tests, but local browser execution was blocked by the container administrator’s localhost policy and browser CDN DNS restrictions. This was not marked as passed. GitHub CI and the target Windows upgrade script are configured to execute the browser journeys in environments where browser installation and localhost navigation are permitted.

## Final local quality evidence

- Backend tests: 16 passed.
- Measured backend line coverage: 60.22%; 60% gate passed.
- Release-integrity tests: 21 passed.
- Requirement traceability: 17 requirements verified.
- Ruff and Python compilation: passed.
- Frontend production build: passed.
- npm high-severity audit: 0 vulnerabilities.
- Playwright: 18 tests discovered; local execution blocked by artifact-container administrator policy and therefore not claimed as passed.
