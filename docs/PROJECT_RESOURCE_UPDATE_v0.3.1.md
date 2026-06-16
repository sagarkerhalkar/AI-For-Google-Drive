# Project Resource Update — v0.3.1

**Date:** 2026-06-16  
**Release:** 0.3.1

## Requirements recorded

- One-time per-user Google email consent with encrypted persistent token refresh.
- Premium SaaS UI, smaller fonts, animation and subtle 3D effects.
- Admin-controlled logo and branding.
- Complete created/uploaded/modified/owner/sharing inventory and Excel/PDF/CSV exports.
- Universal English/Hindi/Hinglish AI foundation, private user identity/profile and Sagar Kerhalkar product attribution.
- Future removal/deletion/access-loss footprint beginning at an explicit baseline time.
- Restore/permanent delete deferred until write scopes and two-step verification are production-ready.
- Incremental complete source, debugging, multi-platform support, CI/CD and tests.
- GitHub synchronisation requirement.

## Issues and diagnostic findings

1. Existing OAuth authorization always used `prompt=consent`, which could repeatedly show permission screens.
2. Search showed modified time but did not expose created/uploaded time in the table.
3. No complete Excel/PDF export existed.
4. UI typography and visual hierarchy were too large/basic for the desired SaaS experience.
5. Organisation branding was not editable.
6. No future removal footprint or Drive Changes cursor existed.
7. No universal/profile-aware AI endpoint existed.
8. GitHub repository content writes through the connected integration previously returned HTTP 403.

## Code changes

- Added migration `0002_governance`.
- Added persistent one-time-consent behaviour.
- Added extended Drive fields, created filters/sorts, inventory export and audit.
- Added branding API/UI.
- Added AI chat shell and private profile foundation.
- Added Drive ledger and change tracking.
- Added responsive SaaS UI, reduced motion, diagnostics, CI, CodeQL, Dependabot and local Git publisher.

## Test evidence

- Backend: 11 tests passed.
- Frontend TypeScript and Vite production build passed.
- Release-integrity suite validates version, migration, consent, inventory, exports, branding, AI, footprint, ports and CI resources.

## Deployment

Use `docs/UPGRADE_TO_V0.3.1.md`. Create the removal baseline only after v0.3.1 is running and verified; footprint history begins from that time.
