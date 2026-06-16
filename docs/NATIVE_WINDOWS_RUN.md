# Native Windows run guide

1. Confirm service `PostgreSQL18-AIDrive-5434` is running.
2. Extract v0.2.1 to `D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.2.1`.
3. Run `scripts\setup_native_windows.ps1` once.
4. Run `scripts\start_all.ps1` whenever the application is needed.
5. Browse to `http://localhost:3000`.
6. API diagnostics are at `http://localhost:8000/docs`.
7. Run `scripts\stop_all.ps1` to stop only this project's web and API processes.

The PostgreSQL Windows service continues running automatically and should not be manually started with `pg_ctl`.
