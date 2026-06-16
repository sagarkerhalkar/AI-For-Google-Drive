from datetime import datetime, timezone

from app.db import SessionLocal
from app.models import DriveItemLedger, GoogleConnection, User
from app.services.ai_drive import extract_subject, parse_drive_intent


def login_token(client) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "StrongPass123!"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def create_connection() -> int:
    with SessionLocal() as db:
        user = db.query(User).filter(User.email == "admin@example.com").one()
        connection = GoogleConnection(
            organization_id=user.organization_id,
            user_id=user.id,
            google_email="admin@example.com",
            encrypted_access_token="encrypted",
            tracking_started_at=datetime.now(timezone.utc),
            last_synced_at=datetime.now(timezone.utc),
        )
        db.add(connection)
        db.flush()
        connection_id = connection.id
        db.commit()
        return connection_id


def test_parse_hinglish_search_count_owner_and_examples() -> None:
    search = parse_drive_intent("miya nasruddin ka video khojo")
    assert search.kind == "search"
    assert search.file_type == "video"
    assert search.query == "miya nasruddin"

    count = parse_drive_intent("drive me kitne video hi total")
    assert count.kind == "count"
    assert count.file_type == "video"

    owner = parse_drive_intent("Accounts Dissolution of Partnership Firm.mp4 iska owner kon hi")
    assert owner.kind == "owner"
    assert "Accounts" in owner.query
    assert "Partnership" in owner.query

    multi = parse_drive_intent("mujhe kabir ke dohe ka video ya pdf chahiye")
    assert multi.kind == "search"
    assert multi.file_type == "all"
    assert "kabir" in multi.query

    examples = parse_drive_intent("example bataiye kya search kar sakte ho")
    assert examples.kind == "examples"


def test_extract_subject_removes_search_fillers() -> None:
    assert extract_subject("tapu mam ki image search karo", "image") == "tapu"


def test_ai_returns_real_drive_results(monkeypatch, client) -> None:
    create_connection()
    token = login_token(client)

    files = [
        {
            "id": "v1",
            "name": "Miya Nasruddin Story.mp4",
            "mimeType": "video/mp4",
            "createdTime": "2026-06-16T10:00:00Z",
            "modifiedTime": "2026-06-16T10:00:00Z",
            "webViewLink": "https://drive.google.com/file/d/v1/view",
            "owners": [{"displayName": "TAPU"}],
        }
    ]
    monkeypatch.setattr("app.api.routes.ai.search_drive_for_ai", lambda *args, **kwargs: files)
    response = client.post(
        "/api/v1/ai/chat",
        headers={"Authorization": f"Bearer {token}"},
        json={"message": "miya nasruddin ka video khojo"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["source"] == "drive_metadata"
    assert payload["results"][0]["name"] == "Miya Nasruddin Story.mp4"
    assert "matching" in payload["answer"].lower()


def test_ai_owner_lookup_returns_owner(monkeypatch, client) -> None:
    create_connection()
    token = login_token(client)
    files = [
        {
            "id": "f1",
            "name": "Accounts Dissolution of Partnership Firm.mp4",
            "mimeType": "video/mp4",
            "createdTime": "2026-06-16T10:00:00Z",
            "owners": [{"displayName": "Studio Next Toppers"}],
        }
    ]
    monkeypatch.setattr("app.api.routes.ai.search_drive_for_ai", lambda *args, **kwargs: files)
    response = client.post(
        "/api/v1/ai/chat",
        headers={"Authorization": f"Bearer {token}"},
        json={"message": "Accounts Dissolution of Partnership Firm.mp4 iska owner kon hi"},
    )
    assert response.status_code == 200
    assert "Studio Next Toppers" in response.json()["answer"]


def test_ai_video_count_uses_local_footprint(client) -> None:
    connection_id = create_connection()
    with SessionLocal() as db:
        user = db.query(User).filter(User.email == "admin@example.com").one()
        for index in range(3):
            db.add(
                DriveItemLedger(
                    organization_id=user.organization_id,
                    google_connection_id=connection_id,
                    file_id=f"video-{index}",
                    name=f"Video {index}",
                    mime_type="video/mp4",
                    status="active",
                    first_seen_at=datetime.now(timezone.utc),
                    last_seen_at=datetime.now(timezone.utc),
                )
            )
        db.commit()
    token = login_token(client)
    response = client.post(
        "/api/v1/ai/chat",
        headers={"Authorization": f"Bearer {token}"},
        json={"message": "drive me kitne video hi total"},
    )
    assert response.status_code == 200
    assert response.json()["total_matches"] == 3
    assert "3" in response.json()["answer"]


def test_ai_examples_return_clickable_suggestions(client) -> None:
    token = login_token(client)
    response = client.post(
        "/api/v1/ai/chat",
        headers={"Authorization": f"Bearer {token}"},
        json={"message": "example bataiye kya search kar sakte ho"},
    )
    assert response.status_code == 200
    assert len(response.json()["suggestions"]) >= 4


def test_ai_content_request_returns_metadata_and_explicit_pending_boundary(monkeypatch, client) -> None:
    create_connection()
    token = login_token(client)
    files = [
        {
            "id": "p1",
            "name": "Kabir Ke Dohe.pdf",
            "mimeType": "application/pdf",
            "createdTime": "2026-06-16T10:00:00Z",
            "owners": [{"displayName": "Hindi Department"}],
        }
    ]
    monkeypatch.setattr("app.api.routes.ai.search_drive_for_ai", lambda *args, **kwargs: files)
    response = client.post(
        "/api/v1/ai/chat",
        headers={"Authorization": f"Bearer {token}"},
        json={"message": "mujhe kabir ke dohe ki pdf chahiye aur usme kya likha hai batao"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["source"] == "drive_content_pending"
    assert payload["results"][0]["name"] == "Kabir Ke Dohe.pdf"
    assert "content" in payload["answer"].lower() or "कंटेंट" in payload["answer"]
