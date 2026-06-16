# Upgrade to v0.4.0

1. Extract beside v0.3.5.
2. Stop v0.3.5; do not stop PostgreSQL 5434.
3. Run:

```powershell
cd "D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.4.0"
Set-ExecutionPolicy -Scope Process Bypass -Force
powershell.exe -NoProfile -ExecutionPolicy Bypass `
  -File ".\scripts\upgrade_to_v0.4.0.ps1" `
  -PreviousRoot "D:\AI-For-Google-Drive\AI-For-Google-Drive-v0.3.5" `
  -SkipBrowserSmoke
```

4. Start the app.
5. Open Branding and click **Reconnect Google / change permissions** once. Google will add read-only content access. This one extra consent is required because v0.3.5 was metadata-only.
6. Open Analytics and click **Index next 10**. Repeat to build the index incrementally.
7. Test:
   - `Miya Nasruddin ka video khojo`
   - `Kabir ke dohe ki PDF me kya likha hai?`
   - `July 2025 ka sara data dikhao`
   - `July 2025 ka data Excel me download karo`
