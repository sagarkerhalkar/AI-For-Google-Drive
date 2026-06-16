# Project resource update — v0.2.3

The following Google integration requirements are now stored in the source package and treated as part of the locked project baseline:

1. Create a dedicated Google Cloud project for AI for Google Drive.
2. Enable Google Drive API.
3. Configure Google Auth Platform branding, audience, and data access.
4. Use a Web application OAuth client.
5. Local web origin: `http://localhost:3000`.
6. Exact local callback: `http://localhost:8000/api/v1/google/callback`.
7. Current scopes: `openid`, `email`, `profile`, and `https://www.googleapis.com/auth/drive.metadata.readonly`.
8. Client secrets must only be stored in local `.env` configuration and must not be committed, logged, screenshotted, or shared in chat.
9. Current Drive permission is metadata-only. No Drive-changing action is enabled.
10. Future Drive-changing actions remain subject to permission checks, action preview, confirmation, and second verification.

Implementation resources:

- `docs/GOOGLE_OAUTH_SETUP.md`
- `scripts/configure_google_oauth.ps1`
- `backend/app/cli.py` command: `google-config-status`
- `.env.example`

## Confirmed Google Cloud resource

- Project name: `AI For Google Drive`
- Project ID: `rosy-petal-499513-a0`
- Organisation: `nexttoppers.com`
- Parent resource: `nexttoppers.com`
- Current status: project created and selected; Google Drive API enablement is the next step.
