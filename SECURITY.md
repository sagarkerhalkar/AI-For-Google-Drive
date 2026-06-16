# Security Policy

Version: 0.4.1

## Current controls

- Organisation-scoped users and data
- Role/custom-permission checks
- Encrypted Google OAuth access and refresh tokens
- One-time consent reuse; deliberate re-consent for scope upgrades/revocation
- Scrypt password hashing and JWT sessions
- Read-only metadata Drive connector
- AI metadata queries use the signed-in user’s connection and permission checks
- Metadata answers are never misrepresented as PDF/video content understanding
- Search audit excludes query content
- Secret-safe Google error handling and diagnostics
- PostgreSQL loopback isolation on port 5434
- Reserved port protection
- No Drive mutation endpoints before preview, approval and second verification
- No internet search before explicit request and confirmation

## Secure development requirements

- Ruff/static analysis, dependency audit, CodeQL and Dependabot
- Tenant/permission negative testing
- Regression test for each defect
- Measured coverage with honest reporting
- Browser/mobile accessibility checks
- No `.env`, credentials, passwords, tokens, databases or private logs in Git
- Protected branches are never force-pushed

## Reporting a vulnerability

Do not open a public issue containing credentials, tokens, personal data or exploit details. Revoke/rotate exposed secrets immediately and contact the repository owner through a private channel.


## Content-index security — v0.4.0

- Only files visible to the connected user can be indexed.
- The content index is tenant- and connection-scoped.
- The app requests read-only content scope; write actions remain unavailable.
- Maximum download size and extracted-text limits reduce denial-of-service risk.
- Unsupported or failed extraction is recorded honestly; scanned PDF OCR and audio/video transcription are not implied.
- Public internet search remains disabled unless the user explicitly requests and confirms it.
