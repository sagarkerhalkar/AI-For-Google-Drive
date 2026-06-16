# Locked Product and Engineering Requirements

Version: 0.3.4
Status: Non-negotiable baseline

Nothing in this document may be removed, ignored, weakened, or silently replaced. Globally useful features may be added when they remain compatible with this baseline.

## Product baseline

1. The platform is multi-organisation and multi-user with strict tenant isolation.
2. AI uses only the signed-in user’s authorised Drive and application data by default.
3. Internet search runs only after the user explicitly asks for it and confirms it; Drive and internet sources are always separated.
4. Drive-changing actions require a complete preview and a separate second verification. Risk policy may also require manager/admin approval.
5. Administrators manage users, roles, custom permissions, Google connections, policies, analytics, audit, branding, password recovery, approvals, and security.
6. Delegated administrators cannot grant more access than they possess.
7. Users may be scoped by organisation, department, team, Drive, folder, file type, action, date, dashboard, report, and sensitivity level.
8. AI search, answers, summaries, reports, downloads, analytics, and actions must enforce the same permissions as Google Drive and the application.
9. Drive inventory includes all permitted files/folders, created/uploaded time, modified time, owner, sharing information, owned/created/shared relationships, size, link, location, type, and deletion/Trash footprint when exposed by Google APIs.
10. Inventory can be sorted/filtered by created/uploaded date, modified date, owner, owned by me, created by me, shared with me, shared by me, type, folder, date, size, Trash, and sharing state.
11. Filtered permitted inventory can be exported to Excel, PDF, and CSV.
12. AI accepts English, Hindi, Hinglish, mixed language, and common spelling mistakes, and responds in the requested or detected language.
13. Universal AI handles greetings and normal questions, private user-profile knowledge, product attribution, and permission-aware Drive knowledge.
14. Product idea attribution records Sagar Kerhalkar as product creator/vision owner unless an authorised administrator changes the displayed branding metadata.
15. Private AI memory is isolated per user, user-reviewable, correctable, deletable, and audited.
16. AI content understanding must support PDFs, scanned PDFs/OCR, Docs, Word, Sheets/Excel, Slides/PowerPoint, images, audio, video, subtitles, and transcripts, with page/slide/sheet/timestamp citations when implemented.
17. Complete audit and reporting includes every event exposed by connected APIs and every application action, approval, confirmation, failure, old/new value, actor, device/IP, organisation, and timestamp.
18. Removal tracking preserves last-known metadata and distinguishes active, trashed, restored, removed/inaccessible, and permanently deleted only when evidence supports that classification.
19. One-time Google OAuth consent is stored securely and reused. Re-consent occurs only for first connection, revoked access, explicit reconnect, or scope upgrade.
20. Admin can change the organisation logo, product name, tagline, accent colour, and approved creator attribution.
21. UI must be premium SaaS quality with professional typography, restrained animation/3D depth, accessibility, speed, and consistent experience across every page.
22. Search must prioritise precise filename matches, require all meaningful terms for multi-word requests, remove English/Hindi/Hinglish filler words, and use Google indexed-content fallback only when filename search returns no match.
23. The application must never send unsupported server-side sorting with Google Drive `fullText` queries; indexed-content results must use relevance order or safe local sorting and clearly disclose the strategy.
24. Failed searches must clear stale results and show an actionable, non-technical recovery message.
25. AI must execute real permission-aware Drive metadata operations for supported intents, including finding files by name/type, counting active file types, identifying owners, showing created/uploaded times, and returning clickable Drive results.
26. AI may not pretend that it read file contents. Until content-access scopes and extraction are implemented, it must clearly distinguish metadata results from content summaries.

## Permanent engineering rules

1. Every feature must be optimised and verified for supported mobile, tablet, laptop, desktop, Apple, Windows, Android, iOS/iPadOS, Linux/macOS build targets, and current Chrome/Edge/Firefox/Safari engines.
2. Every change requires debugging evidence, unit tests, integration tests, applicable end-to-end tests, regression tests, security tests, permission/tenant tests, TypeScript/build validation, dependency audit, CI/CD, documentation, changelog, test report, upgrade and rollback consideration.
3. Every function, executable line, and requirement must be covered by measurable test evidence. The long-term target is 100% line/branch coverage; reports must state the measured value honestly and may not claim 100% before proof exists.
4. Requirement-to-test traceability must be updated for every release.
5. The complete latest source replaces the prior source baseline while preserving version history, issue log, activity log, test evidence, and deployment instructions.
6. Every approved release must be pushed to `sagarkerhalkar/AI-For-Google-Drive` when access allows. The maintainer is authorised to use a safe feature/release branch and pull request when direct `main` updates are blocked or inappropriate. Protected branches must not be force-pushed.
7. Secrets, `.env`, OAuth credentials, passwords, tokens, databases, and private logs must never be committed.
8. A feature is not complete until backend, frontend, permissions, audit, error handling, performance, accessibility, tests, documentation, upgrade, and rollback impact are addressed.

See `docs/ENGINEERING_GUARDRAILS.md` and `docs/REQUIREMENT_TRACEABILITY.md`.

## Native Windows deployment

Docker remains optional. Native Windows uses:

- Web UI: `127.0.0.1:3000`
- API: `127.0.0.1:8000`
- Isolated PostgreSQL: `127.0.0.1:5434`
- Optional Redis: `127.0.0.1:6380`

The project must never bind to occupied/reserved ports `80`, `8080`, `2277`, `2278`, `5433`, or `9000`.
