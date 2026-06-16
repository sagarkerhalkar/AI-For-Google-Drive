from __future__ import annotations

from datetime import datetime, timezone
from io import BytesIO

from openpyxl import Workbook

from app.db import SessionLocal
from app.models import DriveItemLedger, GoogleConnection, User
from app.services.content_intelligence import (
    _latin_phonetic,
    extract_content,
    ledger_semantic_search,
    parse_smart_query,
)


def login_token(client) -> str:
    response = client.post("/api/v1/auth/login", json={"email": "admin@example.com", "password": "StrongPass123!"})
    return response.json()["access_token"]


def create_connection(scopes: list[str] | None = None) -> int:
    with SessionLocal() as db:
        user = db.query(User).filter(User.email == "admin@example.com").one()
        connection = GoogleConnection(
            organization_id=user.organization_id,
            user_id=user.id,
            google_email=user.email,
            encrypted_access_token="encrypted",
            scopes=scopes or [],
            tracking_started_at=datetime.now(timezone.utc),
        )
        db.add(connection)
        db.flush()
        result = connection.id
        db.commit()
        return result


def test_parse_month_year_and_excel_export() -> None:
    plan = parse_smart_query("July 2025 ka sara data Excel me download karo")
    assert plan.action == "export"
    assert plan.export_format == "xlsx"
    assert plan.created_after == datetime(2025, 7, 1, tzinfo=timezone.utc)
    assert plan.created_before == datetime(2025, 8, 1, tzinfo=timezone.utc)
    assert plan.query == ""


def test_parse_roman_hindi_content_request() -> None:
    plan = parse_smart_query("Kabir ke dohe ki PDF me kya likha hai batao")
    assert plan.action == "answer"
    assert plan.file_type == "pdf"
    assert plan.asks_for_content is True
    assert plan.topic == "Kabir ke Dohe"


def test_phonetic_normalisation_bridges_scripts() -> None:
    latin = _latin_phonetic("miya nasruddin")
    devanagari = _latin_phonetic("मियाँ नसरुद्दीन")
    assert "miy" in latin and "miy" in devanagari
    assert "nas" in latin and "nas" in devanagari


def test_ledger_semantic_search_finds_devanagari_from_roman_query() -> None:
    connection_id = create_connection()
    with SessionLocal() as db:
        user = db.query(User).filter(User.email == "admin@example.com").one()
        db.add(DriveItemLedger(
            organization_id=user.organization_id,
            google_connection_id=connection_id,
            file_id="hindi-1",
            name="मियाँ नसरुद्दीन की कहानी.mp4",
            mime_type="video/mp4",
            owner_snapshot=[{"displayName": "Hindi Department"}],
            created_time=datetime(2025, 7, 10, tzinfo=timezone.utc),
            status="active",
            first_seen_at=datetime.now(timezone.utc),
            last_seen_at=datetime.now(timezone.utc),
        ))
        db.commit()
        connection = db.get(GoogleConnection, connection_id)
        results = ledger_semantic_search(db, connection, query="miya nasruddin", file_type="video")
        assert results
        assert results[0]["id"] == "hindi-1"


def test_extract_xlsx_preserves_sheet_and_rows() -> None:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "July 2025"
    sheet.append(["Student", "Score"])
    sheet.append(["Asha", 91])
    buffer = BytesIO()
    workbook.save(buffer)
    text, structure = extract_content(
        buffer.getvalue(),
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    assert "Asha" in text
    assert structure["sheets"][0]["name"] == "July 2025"


def test_ai_export_returns_download_action(monkeypatch, client) -> None:
    create_connection()
    monkeypatch.setattr("app.api.routes.ai.search_drive_for_ai", lambda *args, **kwargs: [])
    token = login_token(client)
    response = client.post(
        "/api/v1/ai/chat",
        headers={"Authorization": f"Bearer {token}"},
        json={"message": "July 2025 ka sara data Excel me download karo"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["action"]["type"] == "download"
    assert "created_after=2025-07-01" in payload["action"]["url"]


def test_smart_analytics_uses_metadata_classification(client) -> None:
    connection_id = create_connection()
    with SessionLocal() as db:
        user = db.query(User).filter(User.email == "admin@example.com").one()
        db.add(DriveItemLedger(
            organization_id=user.organization_id,
            google_connection_id=connection_id,
            file_id="kabir-1",
            name="Class 8 Hindi Kabir ke Dohe Chapter 5.pdf",
            mime_type="application/pdf",
            created_time=datetime(2025, 7, 1, tzinfo=timezone.utc),
            status="active",
            first_seen_at=datetime.now(timezone.utc),
            last_seen_at=datetime.now(timezone.utc),
        ))
        db.commit()
    token = login_token(client)
    response = client.get("/api/v1/intelligence/analytics", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    payload = response.json()
    assert any(row["label"] == "Hindi" for row in payload["subjects"])
    assert any("Kabir" in row["label"] for row in payload["topics"])
