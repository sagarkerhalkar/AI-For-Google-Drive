# Project Resource Update — v0.3.3

Date: 2026-06-16

## Reported issue
The Windows upgrade stopped at the backend coverage gate. All 16 tests passed, but measured coverage was 57.73%, below the configured 60% threshold.

## Root cause
The release package claimed a measured result above 60%, but the Windows/Python 3.14 execution path counted additional executable schema/module statements and exposed insufficient CLI/auth route coverage.

## Corrective changes
- Added CLI and authentication regression tests.
- Added password change, reset, private AI profile and invalid-auth tests.
- Fixed timezone-naive password-reset expiry handling.
- Added `scripts/repair_v0.3.2_coverage.ps1` to patch and resume an interrupted v0.3.2 upgrade.
- Kept the 60% quality gate; it was not lowered or bypassed.

## Validation
- Backend tests: 23 passed.
- Backend coverage: 68.12% in artifact validation.
- The long-term mandatory target remains 100% executable-line and branch coverage.

## Deployment instruction
For an already interrupted v0.3.2 folder, run the repair script. For a clean deployment, use v0.3.3 and `upgrade_to_v0.3.3.ps1`.
