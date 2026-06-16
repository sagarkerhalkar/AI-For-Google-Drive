# Repairing a partial v0.2.0 installation

Use this only when the API starts but the frontend reports `vite is not recognized`, migrations fail with `invalid interpolation syntax`, or the `users` table is missing.

1. Close the API and frontend PowerShell windows.
2. Copy `scripts/repair_v0.2.0.ps1` into the existing v0.2.0 `scripts` directory, or run it from the v0.2.1 package against its own project directory.
3. Open PowerShell as Administrator in the project root.
4. Run:

```powershell
Set-ExecutionPolicy -Scope Process Bypass -Force
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\scripts\repair_v0.2.0.ps1"
```

The repair script:

- rotates the `ai_drive_app` database password;
- updates `.env` safely;
- fixes Alembic handling of URL-encoded passwords;
- reinstalls frontend dependencies from the public npm registry;
- applies database migrations;
- creates the first organisation administrator when necessary;
- runs tests and builds the frontend.
