# Contributing

## Non-negotiable rule

Do not remove, ignore, weaken, or silently replace a locked requirement. Read `REQUIREMENTS.md` and `docs/ENGINEERING_GUARDRAILS.md` before changing code.

## Required pull-request checklist

- Requirement ID and traceability register updated
- Issue reproduced and diagnostic finding recorded
- Tenant, permission, privacy, and audit impact reviewed
- Error handling and performance impact implemented
- Unit tests added for every changed function/business rule
- Integration and negative security tests added where applicable
- End-to-end test added for affected user journeys
- Responsive mobile/tablet/desktop and accessibility impact checked
- Windows, Linux, macOS and browser CI impact checked
- Measured coverage report updated; no unsupported 100% claim
- Documentation, changelog, test report, upgrade, and rollback notes updated
- Secrets scan performed
- Complete source version updated

## Branch and GitHub policy

The maintainer may create `feature/*`, `fix/*`, or `release/*` branches and open a pull request when direct `main` updates are blocked or unsafe. Never force-push a protected branch. A release is not considered synchronised until the GitHub commit SHA is recorded or the failed push is documented with a safe retry command.

## Commit examples

- `feat(search): add permission-aware semantic search`
- `fix(search): remove N+1 ledger writes and invalid filter combination`
- `security(oauth): rotate encrypted refresh token`
- `test(platform): add WebKit and mobile viewport coverage`
- `docs(requirements): lock cross-platform and CI quality rules`
