# Project Resource Update — v0.4.0

Date: 2026-06-16

## User feedback addressed
The user rejected alias-only metadata search and placeholder analytics. The application must understand Roman Hindi/Hinglish without requiring Devanagari input, read supported file content, infer category/subject/chapter/topic/subtopic, interpret month/year requests, and initiate downloads from AI chat.

## Code changes
- Added deterministic multilingual smart-query planner.
- Added phonetic Roman/Devanagari ledger fallback.
- Added Drive content index model and migration.
- Added on-demand PDF/Docs/Sheets/Slides/DOCX/XLSX/PPTX/text/CSV/JSON extraction.
- Added page/slide/sheet/row citation structure.
- Added authenticated AI download actions.
- Replaced analytics placeholder with real buckets.
- Added one-time read-only content permission upgrade.

## Tests
44 backend tests passed. Coverage 70.82%. Frontend production build passed.

## Known limitations
OCR and audio/video transcription are scheduled for v0.4.1. A generative model adapter is scheduled for v0.5.0; v0.4.0 uses deterministic retrieval and extractive answers to avoid fabricated content.
