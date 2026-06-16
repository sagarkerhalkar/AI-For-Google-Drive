from datetime import datetime, timezone

from app.core.config import settings
from app.db import SessionLocal
from app.models import GoogleConnection, User
from app.services.google import build_authorization_url, build_drive_query


def login_token(client) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "StrongPass123!"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_created_filters_owned_by_me_and_created_sort_query() -> None:
    query = build_drive_query(
        created_after=datetime(2026, 1, 1, tzinfo=timezone.utc),
        created_before=datetime(2026, 6, 1, tzinfo=timezone.utc),
        owned_by_me=True,
    )
    assert "createdTime >= '2026-01-01T00:00:00Z'" in query
    assert "createdTime <= '2026-06-01T00:00:00Z'" in query
    assert "'me' in owners" in query


def test_branding_can_be_saved_and_read(client) -> None:
    token = login_token(client)
    payload = {
        "app_name": "Universe Grade Workspace",
        "tagline": "Beautiful governed intelligence",
        "logo_data_url": None,
        "accent_color": "#7857ff",
        "product_creator": "Sagar Kerhalkar",
    }
    saved = client.put(
        "/api/v1/admin/branding",
        headers={"Authorization": f"Bearer {token}"},
        json=payload,
    )
    assert saved.status_code == 200
    fetched = client.get(
        "/api/v1/admin/branding",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert fetched.status_code == 200
    assert fetched.json()["app_name"] == "Universe Grade Workspace"
    assert fetched.json()["product_creator"] == "Sagar Kerhalkar"


def test_ai_name_idea_and_hinglish(client) -> None:
    token = login_token(client)
    headers = {"Authorization": f"Bearer {token}"}
    name = client.post("/api/v1/ai/chat", headers=headers, json={"message": "What is my name?"})
    assert name.status_code == 200
    assert "Admin" in name.json()["answer"]
    idea = client.post("/api/v1/ai/chat", headers=headers, json={"message": "Ye idea kiska hai?"})
    assert idea.status_code == 200
    assert "Sagar Kerhalkar" in idea.json()["answer"]


def test_existing_google_refresh_token_avoids_repeated_consent(monkeypatch) -> None:
    monkeypatch.setattr(settings, "google_client_id", "client.apps.googleusercontent.com")
    monkeypatch.setattr(settings, "google_client_secret", "secret")
    with SessionLocal() as db:
        user = db.query(User).filter(User.email == "admin@example.com").one()
        connection = GoogleConnection(
            organization_id=user.organization_id,
            user_id=user.id,
            encrypted_access_token="encrypted",
            encrypted_refresh_token="encrypted-refresh",
            scopes=["scope"],
        )
        url = build_authorization_url(user, connection)
        assert "prompt=consent" not in url
        forced = build_authorization_url(user, connection, force_consent=True)
        assert "prompt=consent" in forced


def test_google_error_message_is_safe_and_actionable() -> None:
    import httpx
    from app.services.google import GoogleDriveAPIError, _raise_for_google_error

    response = httpx.Response(
        403,
        json={
            "error": {
                "message": "Request had insufficient authentication scopes.",
                "errors": [{"reason": "insufficientPermissions"}],
            }
        },
    )
    try:
        _raise_for_google_error(response)
        raise AssertionError("Expected GoogleDriveAPIError")
    except GoogleDriveAPIError as exc:
        assert "Reconnect Google" in str(exc)
        assert exc.status_code == 403
