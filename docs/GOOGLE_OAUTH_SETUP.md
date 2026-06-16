# Google OAuth and Google Drive API Setup

**Project:** AI for Google Drive  
**Release:** v0.2.5  
**Local web:** `http://localhost:3000`  
**OAuth callback:** `http://localhost:8000/api/v1/google/callback`

This guide records the complete Google Cloud configuration required by the current source. The application requests metadata-only Google Drive access in this release.

## Official links

- Create a Google Cloud project: https://console.cloud.google.com/projectcreate
- Enable Google Drive API: https://console.cloud.google.com/flows/enableapi?apiid=drive.googleapis.com&project=rosy-petal-499513-a0
- Google Auth Platform — Branding: https://console.cloud.google.com/auth/branding
- Google Auth Platform — Audience: https://console.cloud.google.com/auth/audience
- Google Auth Platform — Data Access: https://console.cloud.google.com/auth/scopes
- Google Auth Platform — Clients: https://console.cloud.google.com/auth/clients
- Official Drive quickstart: https://developers.google.com/workspace/drive/api/quickstart/python
- Official web-server OAuth guide: https://developers.google.com/identity/protocols/oauth2/web-server
- Official Drive scope reference: https://developers.google.com/workspace/drive/api/guides/api-specific-auth

## Confirmed Google Cloud project

- Project name: `AI For Google Drive`
- Project ID: `rosy-petal-499513-a0`
- Organisation: `nexttoppers.com`
- Parent resource: `nexttoppers.com`
- Status: Created and selected in Google Cloud Console on 2026-06-15.

## 1. Create the Google Cloud project

1. Open the project-creation link.
2. Sign in using the Google account that will own the Cloud project.
3. Set **Project name** to `AI For Google Drive - Next Toppers`.
4. Select the correct organisation and location when Google shows those fields.
5. Click **Create**.
6. Wait until project creation finishes, then select the new project in the project selector.

## 2. Enable Google Drive API

1. Open the Drive API enable link while the new project is selected.
2. Confirm the page shows **Google Drive API**.
3. Click **Enable**.
4. Wait until the API overview page appears.

## 3. Configure Google Auth Platform branding

Open **Branding**. If Google shows **Get started**, click it. Enter:

- App name: `Next Toppers AI Workspace`
- User support email: `itmanager@nexttoppers.com`
- Developer contact email: `itmanager@nexttoppers.com`

Accept Google's user-data policy only after reviewing it, then save.

> **App-name compliance:** Google rejected `AI for Google Drive` as the OAuth consent-screen name. The accepted project OAuth app name is `Next Toppers AI Workspace`. The Google Cloud project name may remain unchanged.

## 4. Choose the audience

Open **Audience**.

- Choose **Internal** only when every connecting account belongs to the same Google Workspace organisation and your Workspace allows internal OAuth applications.
- Choose **External** when personal Gmail accounts, customers, or multiple organisations will connect.

For External testing, keep the app in testing mode and add the Google account used for testing under **Test users**.

## 5. Add Data Access scopes

Open **Data Access**, click **Add or remove scopes**, and add:

```text
openid
email
profile
https://www.googleapis.com/auth/drive.metadata.readonly
```

The Drive metadata scope can list metadata for files accessible to the authorising user. It does not give this release permission to modify Drive files. Google classifies this Drive metadata scope as restricted, so an External production application can require Google verification and additional compliance steps.

## 6. Create the OAuth client

Open **Clients**, click **Create Client**, and use:

- Application type: **Web application**
- Name: `Next Toppers AI Workspace Local`

Authorized JavaScript origins:

```text
http://localhost:3000
```

Authorized redirect URIs:

```text
http://localhost:8000/api/v1/google/callback
```

The callback must match exactly, including `http`, `localhost`, port `8000`, path, letter case, and the absence of a trailing slash. Localhost HTTP is permitted for local testing.

Click **Create**. Copy the Client ID and Client Secret, but never paste the secret into chat, tickets, screenshots, or Git.

## 7. Save credentials safely in the application

Place `configure_google_oauth.ps1` in the `scripts` folder of the installation you are currently running. For the repaired installation used during setup, run from Administrator PowerShell:

```powershell
cd "D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.2.0"

powershell.exe -NoProfile -ExecutionPolicy Bypass `
    -File ".\scripts\configure_google_oauth.ps1"
```

For a fresh v0.2.2 extraction, replace the folder name with `AI-For-Google-Drive-v0.2.2`.

Paste the Client ID and Client Secret only at the secure prompts. The script updates `.env`, creates a timestamped backup, keeps the secret out of console output, and validates the runtime configuration.

Manual values, for reference:

```env
GOOGLE_CLIENT_ID=your-client-id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your-client-secret
GOOGLE_REDIRECT_URI=http://localhost:8000/api/v1/google/callback
GOOGLE_SCOPES=https://www.googleapis.com/auth/drive.metadata.readonly openid email profile
```

The real `.env` file must never be committed to Git.

## 8. Restart and connect

```powershell
cd "D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.2.0"

powershell.exe -NoProfile -ExecutionPolicy Bypass `
    -File ".\scripts\stop_all.ps1"

powershell.exe -NoProfile -ExecutionPolicy Bypass `
    -File ".\scripts\start_all.ps1"
```

Then:

1. Open `http://localhost:3000`.
2. Sign in to AI for Google Drive.
3. Click **Connect Google Drive**.
4. Select the intended Google account.
5. Review and approve the requested access.
6. Confirm the dashboard shows `Connected: <google-email>`.
7. Click **Load recent files**.

## Troubleshooting

### `redirect_uri_mismatch`

Verify the Google client contains exactly:

```text
http://localhost:8000/api/v1/google/callback
```

Do not substitute `127.0.0.1`, add a trailing slash, change the port, or use HTTPS for this local configuration.

### `Access blocked` or test-user error

For an External app still in testing, add the authorising Google account under **Audience → Test users**.

### Google OAuth is not configured

Run:

```powershell
cd "D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.2.0\backend"
& "..\.venv\Scripts\python.exe" -m app.cli google-config-status
```

### Security notes

- Never share the OAuth Client Secret.
- Never commit `.env`.
- Restrict Cloud-project owner/editor roles.
- Use a dedicated production domain and HTTPS before public deployment.
- Google verification requirements must be completed before broad External production use when restricted scopes are requested.


## Confirmed setup progress

- Google Cloud project created: `rosy-petal-499513-a0`
- Organisation attached: `nexttoppers.com`
- Google Drive API: **Enabled**
- Google Auth Platform: **Configured**
- OAuth app name: `Next Toppers AI Workspace`
- Audience: **Internal** (`nexttoppers.com`)
- Support/contact email: `itmanager@nexttoppers.com`
- Previous rejected app name: `AI for Google Drive` (Google brand-name compliance)
- Next step: create the Web application OAuth client.

Project-specific console links:

- Branding: `https://console.cloud.google.com/auth/branding?project=rosy-petal-499513-a0`
- Audience: `https://console.cloud.google.com/auth/audience?project=rosy-petal-499513-a0`
- Data Access: `https://console.cloud.google.com/auth/scopes?project=rosy-petal-499513-a0`
- Clients: `https://console.cloud.google.com/auth/clients?project=rosy-petal-499513-a0`
