# Project Resource Update — v0.3.5

Date: 2026-06-16  
Release: 0.3.5  
Type: Incremental multilingual intelligence and premium UX release

## User requirements recorded

- AI must understand English, Hindi, Hinglish, Marathi, and Sanskrit.
- A query written in one supported language or transliteration should find authorised Drive titles written in another supported script when controlled aliases exist.
- Drive results must expose category, subject, topic, subtopic, class/grade, language, and tags.
- UI/UX must become a globally competitive, attractive SaaS experience with compact professional typography, responsive behaviour, animation, subtle 3D depth, and accessibility.
- Admin-controlled logo and white-label settings remain mandatory.
- All previous locked requirements remain unchanged.

## Diagnostic findings

The v0.3.4 interface was functional but visually flat and dense. It used limited multilingual intent detection, lacked cross-script query expansion, and did not expose semantic category metadata in the UI.

## Code changes

- Added `backend/app/services/multilingual.py` for language detection, controlled aliases, semantic category/subject/topic/subtopic/grade classification, and result enrichment.
- Updated Google and AI search services to use multilingual query variants without public internet translation.
- Added semantic metadata to API schemas and AI responses.
- Added semantic chips to Drive and AI result cards.
- Added a premium design-system layer: compact hierarchy, ambient mesh depth, glass panels, improved navigation, refined tables, responsive mobile bottom navigation, focus states, and reduced-motion handling.
- Updated version, upgrade, publishing, setup, diagnostics, documentation, requirements, roadmap, and test traceability.

## Security and truthfulness

- Search remains restricted to the signed-in user’s authorised Drive data.
- Controlled aliases do not send query text to an external translation service.
- Content summaries are not claimed until content-access scopes and extraction are implemented.
- Google OAuth secrets remain local and excluded from source control.

## Test evidence

- Backend: 37 tests passed.
- Multilingual tests cover Hindi, Hinglish, Marathi, Sanskrit, transliteration, classification, grade detection, and metadata preservation.
- Frontend TypeScript and production build passed.
- Release integrity, port policy, CI/CD, platform, accessibility, and requirement traceability remain part of the blocking quality gates.

## Next milestone

v0.4.0 will add permission-aware content extraction for PDFs, Docs, Sheets, Slides, OCR images, audio/video transcripts, grounded summaries, and page/slide/sheet/timestamp citations.
