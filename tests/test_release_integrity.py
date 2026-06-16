from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def test_release_version_is_041() -> None:
    assert read("VERSION").strip() == "0.4.1"
    assert 'app_version: str = "0.4.1"' in read("backend/app/core/config.py")
    assert '"version": "0.4.1"' in read("frontend/package.json")


def test_alembic_escapes_percent_signs() -> None:
    assert 'settings.database_url.replace("%", "%%")' in read("backend/alembic/env.py")


def test_new_migration_contains_governance_fields() -> None:
    migration = read("backend/alembic/versions/0002_branding_ai_profile_drive_ledger.py")
    for required in ["personal_ai_profile", "changes_page_token", "drive_item_ledger", "tracking_started_at"]:
        assert required in migration


def test_one_time_consent_and_refresh_token_logic_exist() -> None:
    service = read("backend/app/services/google.py")
    assert "has_refresh_token" in service
    assert 'params["prompt"] = "consent"' in service
    assert "if force_consent or not has_refresh_token" in service
    assert "_refresh" in service


def test_complete_inventory_created_owner_and_sharing_fields_exist() -> None:
    service = read("backend/app/services/google.py")
    frontend = read("frontend/src/App.tsx")
    for field in ["createdTime", "modifiedTime", "ownedByMe", "sharingUser", "lastModifyingUser", "sharedWithMeTime"]:
        assert field in service
        assert field in frontend
    assert "Created / uploaded" in frontend
    assert "created_desc" in frontend
    assert "created_asc" in frontend


def test_excel_pdf_csv_export_is_implemented() -> None:
    route = read("backend/app/api/routes/google.py")
    frontend = read("frontend/src/App.tsx")
    assert '@router.get("/export")' in route
    assert "Workbook" in route
    assert "SimpleDocTemplate" in route
    assert "csv.writer" in route
    assert "exportInventory('xlsx')" in frontend
    assert "exportInventory('pdf')" in frontend
    assert "exportInventory('csv')" in frontend


def test_admin_branding_logo_and_small_saas_ui_exist() -> None:
    admin = read("backend/app/api/routes/admin.py")
    frontend = read("frontend/src/App.tsx")
    css = read("frontend/src/styles.css")
    assert '@router.put("/branding"' in admin
    assert "Logo (PNG/JPEG/WebP" in frontend
    assert "accent_color" in frontend
    assert "tilt-card" in css
    assert "prefers-reduced-motion" in css
    assert "font-size:clamp(1.65rem" in css


def test_universal_ai_supports_profile_idea_and_languages() -> None:
    ai = read("backend/app/api/routes/ai.py")
    frontend = read("frontend/src/App.tsx")
    assert "detect_language" in ai
    assert "Sagar Kerhalkar" in ai
    assert "what is my name" in ai
    assert "मेरा नाम" in ai
    assert "Hinglish" in frontend


def test_removal_footprint_is_cautious_and_future_scoped() -> None:
    service = read("backend/app/services/google.py")
    model = read("backend/app/models.py")
    frontend = read("frontend/src/App.tsx")
    assert "removed_or_inaccessible" in service
    assert "permanent deletion is not assumed" in service
    assert "DriveItemLedger" in model
    assert "FROM TRACKING START FORWARD" in frontend
    assert "Create baseline" in frontend


def test_search_audit_does_not_store_query_text() -> None:
    route = read("backend/app/api/routes/google.py")
    assert '"query_present"' in route
    assert '"query_length"' in route
    assert '"query": query' not in route


def test_reserved_ports_and_database_isolation_remain_locked() -> None:
    ports = read("config/ports.env")
    guide = read("docs/POSTGRESQL_ISOLATION.md")
    for port in ["80", "8080", "2277", "2278", "5433", "9000"]:
        assert port in ports or port in guide
    assert "5434" in ports


def test_ci_cd_debug_and_cross_platform_resources_exist() -> None:
    assert (ROOT / ".github/workflows/ci.yml").is_file()
    assert (ROOT / ".github/workflows/codeql.yml").is_file()
    assert (ROOT / ".github/dependabot.yml").is_file()
    assert (ROOT / "scripts/diagnose_native_windows.ps1").is_file()
    assert (ROOT / "docs/PLATFORM_SUPPORT.md").is_file()
    assert (ROOT / "docs/DEBUGGING.md").is_file()


def test_github_publish_script_and_upgrade_exist() -> None:
    assert (ROOT / "scripts/publish_to_github.ps1").is_file()
    upgrade = read("scripts/upgrade_to_v0.4.1.ps1")
    assert "alembic" in upgrade
    assert "pytest" in upgrade
    assert "npm" in upgrade


def test_google_cloud_configuration_is_preserved() -> None:
    env_example = read(".env.example")
    guide = read("docs/GOOGLE_OAUTH_SETUP.md")
    assert "rosy-petal-499513-a0" in env_example
    assert "nexttoppers.com" in env_example
    assert "Next Toppers AI Workspace" in guide


def test_lockfile_uses_public_registry() -> None:
    lock = read("frontend/package-lock.json")
    assert "packages.applied-caas-gateway1.internal.api.openai.org" not in lock
    assert "https://registry.npmjs.org/" in lock


def test_permanent_engineering_guardrails_and_traceability_exist() -> None:
    guardrails = read("docs/ENGINEERING_GUARDRAILS.md")
    requirements = read("REQUIREMENTS.md")
    traceability = read("config/requirement_traceability.json")
    for phrase in ["Cross-platform", "Debugging, testing, CI/CD", "GitHub source-of-truth"]:
        assert phrase in guardrails
    assert "Every function, executable line, and requirement" in requirements
    assert '"ENG-PLATFORM-001"' in traceability
    assert (ROOT / "scripts/verify_requirement_traceability.py").is_file()


def test_ci_covers_windows_linux_macos_and_browser_engines() -> None:
    ci = read(".github/workflows/ci.yml")
    for target in ["ubuntu-latest", "windows-latest", "macos-latest", "chromium", "firefox", "webkit"]:
        assert target in ci
    assert "--cov-fail-under=60" in ci
    assert "verify_requirement_traceability.py" in ci
    assert (ROOT / ".github/workflows/release.yml").is_file()


def test_search_performance_and_error_regressions_are_present() -> None:
    service = read("backend/app/services/google.py")
    route = read("backend/app/api/routes/google.py")
    frontend = read("frontend/src/App.tsx")
    assert "DriveItemLedger.file_id.in_(file_ids)" in service
    assert "MATCH_ALL_PHRASES" in service
    assert "GoogleDriveAPIError" in service
    assert "_validate_filter_combination" in route
    assert "page_size', '25'" in frontend
    assert "45_000" in frontend
    assert "owned_by_me: event.target.checked, shared_with_me" in frontend


def test_playwright_mobile_and_desktop_projects_exist() -> None:
    config = read("frontend/playwright.config.ts")
    for project in ["chromium-desktop", "firefox-desktop", "webkit-desktop", "android-pixel", "iphone", "ipad"]:
        assert project in config
    assert (ROOT / "frontend/tests/e2e/responsive.spec.ts").is_file()


def test_github_publisher_has_safe_branch_fallback() -> None:
    publisher = read("scripts/publish_to_github.ps1")
    assert 'FallbackBranch = "release/v0.4.1"' in publisher
    assert "force" not in publisher.lower()
    assert "gh pr create" in publisher



def test_v040_multilingual_content_intelligence_and_premium_ui_exist() -> None:
    service = read("backend/app/services/google.py")
    ai_route = read("backend/app/api/routes/ai.py")
    ai_service = read("backend/app/services/ai_drive.py")
    multilingual = read("backend/app/services/multilingual.py")
    frontend = read("frontend/src/App.tsx")
    css = read("frontend/src/styles.css")
    assert "Smart mode is intentionally two-stage" in service
    assert "sorting is not supported" in service
    assert "search_strategy" in service
    assert "count_drive_type" in ai_route
    assert "search_drive_for_ai" in ai_route
    assert "parse_drive_intent" in ai_service
    for language in ["hindi", "hinglish", "marathi", "sanskrit"]:
        assert language in multilingual
    for field in ["category", "subject", "topic", "subtopic", "grade", "language"]:
        assert field in multilingual
    assert "aiMetadata" in frontend
    assert "मराठी" in frontend
    assert "संस्कृतम्" in frontend
    assert "premium SaaS design system" in css
    assert "mobile bottom navigation" not in css  # implementation is CSS, not a misleading visible label
    assert "ambient-one" in css
    assert "semantic-chips" in css
    assert "prefers-reduced-motion" in css

def test_powershell_scripts_do_not_repeat_known_packaging_or_variable_bugs() -> None:
    for script in (ROOT / "scripts").glob("*.ps1"):
        content = script.read_text(encoding="utf-8")
        assert "\\n" not in content, f"literal escaped newline found in {script.name}"
        assert "$LASTEXITCODE:" not in content, f"ambiguous PowerShell variable found in {script.name}"


def test_v040_content_intelligence_query_planner_and_analytics_exist() -> None:
    service = read("backend/app/services/content_intelligence.py")
    model = read("backend/app/models.py")
    migration = read("backend/alembic/versions/0003_content_intelligence.py")
    route = read("backend/app/api/routes/intelligence.py")
    ai = read("backend/app/api/routes/ai.py")
    frontend = read("frontend/src/App.tsx")
    for phrase in ["parse_smart_query", "ledger_semantic_search", "index_drive_file", "extractive_answer"]:
        assert phrase in service
    for field in ["DriveContentIndex", "extracted_text", "structured_content", "chapter", "topic", "subtopic"]:
        assert field in model or field in migration
    assert '@router.get("/analytics"' in route
    assert 'AIAction(type="download"' in ai
    assert "Index next 10" in frontend
    assert "Content intelligence index" in frontend


def test_v040_scope_upgrade_is_read_only_and_one_time() -> None:
    config = read("backend/app/core/config.py")
    upgrade = read("scripts/upgrade_to_v0.4.1.ps1")
    ai = read("backend/app/api/routes/ai.py")
    assert "drive.readonly" in config
    assert "drive.activity.readonly" in config
    assert "GOOGLE_SCOPES" in upgrade
    assert "Reconnect once" in ai or "Reconnect Google once" in ai
    assert "drive.file" not in config
