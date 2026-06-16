from datetime import datetime, timezone

from app.services.google import (
    _decode_strategy_token,
    _encode_strategy_token,
    build_drive_query,
    escape_drive_query_value,
    search_drive_files,
)


def test_escape_drive_query_value() -> None:
    assert escape_drive_query_value("quinn's paper\\essay") == "quinn\\'s paper\\\\essay"


def test_build_drive_query_name_requires_all_meaningful_terms() -> None:
    query = build_drive_query(query="physics light", search_mode="name", file_type="pdf")
    assert "trashed = false" in query
    assert "name contains 'physics' and name contains 'light'" in query
    assert "mimeType = 'application/pdf'" in query


def test_build_drive_query_full_text_uses_phrase_and_all_terms() -> None:
    query = build_drive_query(
        query="important lesson",
        search_mode="full_text",
        shared_with_me=True,
        modified_after=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )
    assert "fullText contains '\"important lesson\"'" in query
    assert "fullText contains 'important' and fullText contains 'lesson'" in query
    assert "sharedWithMe" in query
    assert "modifiedTime >= '2026-01-01T00:00:00Z'" in query


def test_build_drive_query_can_include_trash() -> None:
    query = build_drive_query(include_trashed=True)
    assert "trashed = false" not in query


def test_all_data_phrase_lists_everything_instead_of_searching_literal_words() -> None:
    query = build_drive_query(query="all data", search_mode="name_or_text")
    assert "name contains" not in query
    assert "fullText contains" not in query
    assert query == "trashed = false"


def test_sentence_style_hinglish_search_removes_fillers_and_requires_useful_terms() -> None:
    query = build_drive_query(
        query="mujhe english communication ka koi video chahiye",
        search_mode="name_or_text",
    )
    assert "mujhe" not in query
    assert "koi" not in query
    assert "chahiye" not in query
    assert "name contains 'english' and name contains 'communication'" in query
    assert "fullText contains '\"english communication video\"'" in query


def test_strategy_tokens_round_trip() -> None:
    token = _encode_strategy_token("full_text", "google-token")
    assert token == "t:google-token"
    assert _decode_strategy_token(token) == ("full_text", "google-token")
    assert _decode_strategy_token("n:abc") == ("name", "abc")


def test_smart_search_uses_name_first_and_does_not_send_fulltext_orderby(monkeypatch) -> None:
    from app.services import google as google_service

    calls: list[dict] = []

    def fake_get(_db, _connection, _url, *, params, client=None):
        calls.append(dict(params))
        if "fullText contains" in str(params["q"]):
            return {
                "files": [{"id": "1", "name": "Miya Nasruddin.mp4", "mimeType": "video/mp4"}],
                "nextPageToken": "next",
            }
        return {"files": []}

    monkeypatch.setattr(google_service, "_google_get", fake_get)
    monkeypatch.setattr(google_service, "record_drive_items", lambda *args, **kwargs: None)
    result = search_drive_files(
        object(),
        object(),
        query="miya nasruddin",
        search_mode="name_or_text",
        sort_by="created_desc",
    )
    assert len(calls) == 2
    assert "orderBy" in calls[0]
    assert "fullText contains" not in calls[0]["q"]
    assert "orderBy" not in calls[1]
    assert result["search_strategy"] == "full_text"
    assert result["sort_applied"] is False
    assert result["next_page_token"] == "t:next"


def test_smart_search_stops_after_precise_name_match(monkeypatch) -> None:
    from app.services import google as google_service

    calls: list[dict] = []

    def fake_get(_db, _connection, _url, *, params, client=None):
        calls.append(dict(params))
        return {"files": [{"id": "1", "name": "Miya Nasruddin.mp4", "mimeType": "video/mp4"}]}

    monkeypatch.setattr(google_service, "_google_get", fake_get)
    monkeypatch.setattr(google_service, "record_drive_items", lambda *args, **kwargs: None)
    result = search_drive_files(object(), object(), query="miya nasruddin", search_mode="name_or_text")
    assert len(calls) == 1
    assert "fullText contains" not in calls[0]["q"]
    assert result["search_strategy"] == "name"
    assert result["sort_applied"] is True


def test_mutually_exclusive_ownership_filters_are_rejected(client) -> None:
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "StrongPass123!"},
    )
    token = login.json()["access_token"]
    response = client.get(
        "/api/v1/google/search?shared_with_me=true&owned_by_me=true",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 422
    assert "cannot be selected together" in response.json()["detail"]


def test_drive_ledger_recording_uses_one_bulk_lookup_for_a_page() -> None:
    from sqlalchemy import event

    from app.db import SessionLocal, engine
    from app.models import GoogleConnection, User
    from app.services.google import record_drive_items

    with SessionLocal() as db:
        user = db.query(User).filter(User.email == "admin@example.com").one()
        connection = GoogleConnection(
            organization_id=user.organization_id,
            user_id=user.id,
            encrypted_access_token="encrypted",
        )
        db.add(connection)
        db.flush()

        statements: list[str] = []

        def capture(_conn, _cursor, statement, _parameters, _context, _executemany):
            if statement.lstrip().upper().startswith("SELECT") and "drive_item_ledger" in statement:
                statements.append(statement)

        event.listen(engine, "before_cursor_execute", capture)
        try:
            files = [
                {
                    "id": f"file-{index}",
                    "name": f"File {index}",
                    "mimeType": "application/pdf",
                    "createdTime": "2026-06-16T00:00:00Z",
                    "modifiedTime": "2026-06-16T00:00:00Z",
                }
                for index in range(50)
            ]
            record_drive_items(db, connection, files)
            db.flush()
        finally:
            event.remove(engine, "before_cursor_execute", capture)

        assert len(statements) == 1
