# Project Resource Update — v0.2.5

**Date:** 2026-06-15  
**Project:** AI for Google Drive  
**Google Cloud project ID:** `rosy-petal-499513-a0`

## Completed Google setup activity

1. Google Cloud project created under `nexttoppers.com`.
2. Google Drive API enabled.
3. Google Auth Platform configured successfully.
4. OAuth consent-screen app name changed from rejected `AI for Google Drive` to `Next Toppers AI Workspace`.
5. Audience configured as **Internal** for the current organisation deployment.
6. Support and developer contact email: `itmanager@nexttoppers.com`.

## Diagnostic record

Google rejected the original OAuth app name because it did not comply with app-name requirements. No API, database, or application code failed. The configuration succeeded after using a distinct organisation-owned app name.

## Next controlled step

Create a **Web application** OAuth client with:

- Name: `Next Toppers AI Workspace Local`
- JavaScript origin: `http://localhost:3000`
- Redirect URI: `http://localhost:8000/api/v1/google/callback`

The OAuth client secret must never be pasted into chat, committed to Git, or included in screenshots.
