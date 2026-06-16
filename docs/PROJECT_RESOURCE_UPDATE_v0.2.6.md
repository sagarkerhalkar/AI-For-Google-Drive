# Project Resource Update — v0.2.6

Date: 2026-06-15

## Completed Google setup

- Google Cloud project created and selected.
- Project ID: `rosy-petal-499513-a0`.
- Google Drive API enabled.
- Google Auth Platform configured.
- OAuth application name: `Next Toppers AI Workspace`.
- Audience: Internal (`nexttoppers.com`).
- OAuth web client created.
- Authorized JavaScript origin: `http://localhost:3000`.
- Authorized redirect URI: `http://localhost:8000/api/v1/google/callback`.

## Security rule

The OAuth Client Secret must stay only in the local `.env` file. It must never be committed to Git, pasted into chat, or included in screenshots or documentation.

## Next action

Run `scripts/configure_google_oauth.ps1` inside the working Windows installation, then restart the application and test the Google connection.
