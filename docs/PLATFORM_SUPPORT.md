# Platform Support and Verification Matrix

Version: 0.4.1

## Runtime and build targets

- Windows 11 and supported Windows Server: primary native deployment without Docker.
- Ubuntu Linux: backend/frontend build, tests, security checks and release packaging.
- macOS: backend/frontend source build and tests.
- Android phones/tablets: responsive browser experience.
- iPhone/iPad: responsive WebKit browser experience.

## Browser engines

- Chromium: Chrome and Edge engine coverage.
- Firefox.
- WebKit: Safari engine coverage on desktop and iOS/iPadOS-style device profiles.

The CI uses representative current engines and devices. It cannot literally test every hardware model or obsolete browser release; the supported matrix is explicit and expanded when a defect is reported.

## Responsive requirements

- Navigation remains usable at desktop, tablet and phone widths.
- Search filters collapse without horizontal page overflow.
- Tables provide controlled horizontal scrolling and readable headings.
- AI chat input and messages remain touch usable.
- Admin branding, users, analytics and removal footprint remain usable on small screens.
- Keyboard focus, labels, contrast and touch targets are preserved.
- Reduced-motion preference disables unnecessary movement/3D animation.

## Automated evidence

- GitHub Actions: Windows, Ubuntu and macOS matrices.
- Python 3.12 and 3.13.
- Node 20 and 22.
- Playwright: Chromium desktop, Firefox desktop, WebKit desktop, Pixel 7, iPhone 15 and iPad Pro 11.
- Local Windows upgrade: Chromium desktop and Android viewport smoke tests unless explicitly skipped.
