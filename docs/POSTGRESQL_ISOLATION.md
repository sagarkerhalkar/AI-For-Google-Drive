# PostgreSQL Isolation on Windows

The PostgreSQL service on port `5433` belongs to another application and is a locked external dependency. AI for Google Drive must not connect to, stop, restart, reconfigure, upgrade, back up, restore, or create data inside that service.

AI for Google Drive will use a separate PostgreSQL instance on `127.0.0.1:5434` with:

- Windows service: `AIForGoogleDrivePostgreSQL`
- database: `ai_google_drive`
- application role: `ai_google_drive_app`
- separate data directory and backup location
- separate credentials and permissions

The exact installation script will be added together with the runnable application source and database migrations. Until then, only confirm that port `5434` is free.
