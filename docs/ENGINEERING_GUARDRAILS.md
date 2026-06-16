# Permanent Engineering Guardrails

Version: 0.4.1
Status: Locked — applies to every future change

These rules are part of the product baseline. They may be strengthened, but they may not be removed, ignored, weakened, or silently bypassed.

## 1. Cross-platform and responsive quality

Every user-facing feature must be designed and verified for the supported platform matrix:

- Windows 11 and supported Windows Server native deployment without requiring Docker.
- Linux deployment and CI execution.
- macOS developer build and browser usage.
- Android phones and tablets.
- iPhone and iPad.
- Current stable Chrome, Edge, Firefox, and Safari engines.
- Desktop, laptop, tablet, mobile portrait, and mobile landscape viewports.
- Keyboard navigation, touch targets, screen-reader labels, visible focus, contrast, and reduced-motion preferences.

No feature is complete when it works only on the developer’s desktop. Responsive tables, filters, AI chat, reports, admin controls, and error states must remain usable at supported viewport sizes.

## 2. Debugging, testing, CI/CD, and evidence

Every change must include all applicable items below:

- Reproducible issue description and diagnostic finding.
- Unit tests for functions and business rules.
- Integration tests for API, database, tenant, permission, and external-service boundaries.
- End-to-end browser tests for affected user journeys.
- Negative tests for tenant isolation, role escalation, secret disclosure, and unsafe actions.
- Regression test for every corrected defect.
- Python compile checks and frontend TypeScript/build checks.
- Dependency audit, static analysis, CodeQL, and secret-safe diagnostics.
- Requirement-to-test traceability update.
- Changelog, test report, upgrade/rollback notes, and version update.

The long-term target is 100% executable-line and branch coverage. Coverage must always be measured and published honestly. New or materially changed security/business logic must have direct tests. A release must never claim 100% coverage unless the report proves it.

## 3. GitHub source-of-truth policy

For every approved incremental release:

- The complete source package, not only changed snippets, becomes the new source baseline.
- `VERSION`, README, changelog, requirements, architecture, activity log, test evidence, and upgrade instructions are updated together.
- The release is committed and pushed to `sagarkerhalkar/AI-For-Google-Drive` when credentials/integration allow it.
- The maintainer is authorised to create or change a feature/release branch and open a pull request when direct `main` updates are blocked or unsafe.
- Protected branches must not be force-pushed.
- Secrets, `.env`, OAuth credentials, database passwords, tokens, generated databases, and local logs must never be committed.
- A failed GitHub push must be recorded honestly, with a safe local publish command provided.

## 4. Definition of done

A feature is done only when implementation, permissions, audit behaviour, error handling, performance, accessibility, documentation, tests, upgrade path, and rollback impact are addressed. Visual completion alone is not completion.
