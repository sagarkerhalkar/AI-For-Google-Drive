# Test Report — v0.3.4

Date: 2026-06-16

## Scope

This release specifically validates the reported Drive search and AI metadata defects while retaining all previous inventory, export, governance, branding, removal-footprint and cross-platform controls.

## Automated results

| Gate | Result |
|---|---|
| Python compilation | Passed |
| Ruff static analysis | Passed |
| Backend pytest | 33 passed |
| Backend line coverage | 71.08% |
| Required coverage gate | 60% passed |
| Frontend TypeScript + Vite production build | Passed |
| npm high-severity audit | 0 vulnerabilities |
| Release-integrity tests | 22 passed |
| Requirement traceability | 22 requirements verified |

## Search regression coverage

Automated tests verify:

- multi-word filename search requires all meaningful terms;
- English/Hindi/Hinglish filler words are removed;
- match-all phrases do not become literal keywords;
- Smart mode performs filename search first;
- indexed-content fallback occurs only when filename search has no result;
- `orderBy` is omitted for `fullText` queries;
- filename and indexed-content pagination tokens retain their strategy;
- Shared-with-me and Owned-by-me cannot be selected together;
- Drive ledger records a page with one bulk existing-record query.

## AI metadata regression coverage

Automated tests verify:

- `miya nasruddin ka video khojo` is parsed as a video search;
- `drive me kitne video hi total` is parsed as a count request;
- filename owner questions are parsed and return an owner;
- image search filler words are removed;
- real Drive metadata results are returned in the AI response;
- synchronized Drive footprint counts are used for fast totals;
- example requests return reusable suggested prompts;
- file-content requests remain explicitly marked as pending rather than fabricated.

## Browser/mobile status

Playwright projects remain configured for:

- Chromium desktop / Chrome-Edge engine
- Firefox desktop
- WebKit desktop / Safari engine
- Android Pixel
- iPhone
- iPad

The artifact environment could not download Playwright Chromium because `cdn.playwright.dev` and the Microsoft mirror returned DNS `EAI_AGAIN`. Therefore no local browser pass is claimed. The upgrade script and GitHub CI remain configured to execute browser smoke tests where network/browser installation is available.

## Honest coverage statement

The locked long-term requirement remains 100% executable-line and branch coverage. Current measured backend line coverage is **71.08%**, not 100%. The release passes the current 60% blocking gate and adds targeted regression evidence for the reported defects.
