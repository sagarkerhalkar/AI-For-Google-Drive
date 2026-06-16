# Project Resource Update — v0.4.1

## Reported issue
The user ran `upgrade_to_v0.4.0.ps1`. Dependency installation and Alembic migration `0003_content_intelligence` succeeded, but Ruff stopped the release because of 29 F401/E701 findings.

## Root cause
The newly added AI/content-intelligence files contained unused imports and compact one-line `if`, `elif`, `try`, and `except` statements that violated the repository's enforced Ruff rules. The source package had not been validated against the same Ruff gate used by the Windows upgrade script.

## Corrective action
- Removed unused imports.
- Expanded compact statements into explicit lint-safe blocks.
- Added `upgrade_to_v0.4.1.ps1` with v0.4.0 as the default previous root.
- Kept database migration history unchanged; `alembic upgrade head` resumes safely.
- Updated VERSION, documentation, test evidence, package metadata, publisher fallback branch and manifest.

## Verification
- Ruff: passed.
- Backend tests: 44 passed.
- Coverage: 70.33%; 60% gate passed.
- Frontend production build: passed.
- Release integrity and requirement traceability: passed.

## Security and data impact
No passwords, OAuth secrets, tokens or user data are included in this source package. The failed v0.4.0 upgrade did not delete data; migration 0003 had already committed successfully before lint execution.
