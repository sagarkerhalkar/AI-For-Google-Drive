# Project resource update — v0.2.4

The following Google integration requirements remain part of the locked project baseline:

1. Dedicated Google Cloud project for AI for Google Drive.
2. Google Drive API enabled before OAuth client creation.
3. Google Auth Platform branding, audience, and data access must be configured.
4. OAuth client type must be Web application.
5. Local web origin: `http://localhost:3000`.
6. Exact local callback: `http://localhost:8000/api/v1/google/callback`.
7. Current scopes: `openid`, `email`, `profile`, and `https://www.googleapis.com/auth/drive.metadata.readonly`.
8. Client secrets must stay only in the local `.env` file and must never be committed, logged, screenshotted, or shared in chat.
9. Current Drive permission is metadata-only. No Drive-changing action is enabled.
10. Future Drive-changing actions remain subject to permission checks, action preview, confirmation, and second verification.

## Confirmed Google Cloud resource

- Project name: `AI For Google Drive`
- Project ID: `rosy-petal-499513-a0`
- Organisation: `nexttoppers.com`
- Parent resource: `nexttoppers.com`
- Google Drive API status: **Enabled**
- Next controlled step: configure Google Auth Platform Branding and Audience.

## Implementation resources

- `docs/GOOGLE_OAUTH_SETUP.md`
- `scripts/configure_google_oauth.ps1`
- `backend/app/cli.py` command: `google-config-status`
- `.env.example`
