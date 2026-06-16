from __future__ import annotations

from datetime import datetime, timedelta, timezone
import re
from urllib.parse import urlencode

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_token, decode_token, decrypt_secret, encrypt_secret
from app.models import DriveItemLedger, GoogleConnection, User
from app.services.multilingual import attach_semantic_metadata

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
DRIVE_ABOUT_URL = "https://www.googleapis.com/drive/v3/about"
DRIVE_FILES_URL = "https://www.googleapis.com/drive/v3/files"
DRIVE_CHANGES_URL = "https://www.googleapis.com/drive/v3/changes"
DRIVE_START_PAGE_TOKEN_URL = "https://www.googleapis.com/drive/v3/changes/startPageToken"

DRIVE_FILE_FIELDS = (
    "id,name,mimeType,createdTime,modifiedTime,webViewLink,size,shared,"
    "sharedWithMeTime,driveId,parents,owners(displayName,emailAddress),"
    "sharingUser(displayName,emailAddress),lastModifyingUser(displayName,emailAddress),"
    "ownedByMe,trashed,explicitlyTrashed"
)

FILE_TYPE_QUERIES: dict[str, str] = {
    "folder": "mimeType = 'application/vnd.google-apps.folder'",
    "pdf": "mimeType = 'application/pdf'",
    "document": "(mimeType = 'application/vnd.google-apps.document' or mimeType = 'application/msword' or mimeType = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' or mimeType = 'text/plain')",
    "sheet": "(mimeType = 'application/vnd.google-apps.spreadsheet' or mimeType = 'application/vnd.ms-excel' or mimeType = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' or mimeType = 'text/csv')",
    "presentation": "(mimeType = 'application/vnd.google-apps.presentation' or mimeType = 'application/vnd.ms-powerpoint' or mimeType = 'application/vnd.openxmlformats-officedocument.presentationml.presentation')",
    "image": "mimeType contains 'image/'",
    "video": "mimeType contains 'video/'",
    "audio": "mimeType contains 'audio/'",
    "archive": "(mimeType = 'application/zip' or mimeType = 'application/x-rar-compressed' or mimeType = 'application/x-7z-compressed' or mimeType = 'application/gzip')",
}

SORT_ORDERS: dict[str, str] = {
    "modified_desc": "modifiedTime desc",
    "modified_asc": "modifiedTime",
    "created_desc": "createdTime desc",
    "created_asc": "createdTime",
    "name": "name_natural",
}

MATCH_ALL_PHRASES = {
    "all", "all data", "all files", "all folders", "everything", "my drive",
    "show all", "show all data", "show all files", "complete drive",
    "sab", "sabhi", "sabhi files", "sari files", "saari files",
    "mera sara data", "mera saara data", "mujhe sab dikhao",
}

SEARCH_STOP_WORDS = {
    "a", "an", "and", "are", "for", "from", "in", "is", "me", "my", "of",
    "on", "please", "show", "the", "to", "with", "file", "files", "data",
    "ka", "ki", "ke", "ko", "koi", "mujhe", "mughe", "mera", "meri", "hai",
    "he", "hi", "h", "chahiye", "chaiye", "dhundo", "search", "drive",
}


class GoogleDriveAPIError(RuntimeError):
    """Safe, user-facing representation of a Google Drive API failure."""

    def __init__(self, status_code: int, reason: str, message: str):
        self.status_code = status_code
        self.reason = reason or "google_api_error"
        self.google_message = message
        super().__init__(self._friendly_message())

    def _friendly_message(self) -> str:
        reason = self.reason.lower()
        message = self.google_message or "Google Drive rejected the request."
        if self.status_code == 401:
            return "Google Drive login has expired. Reconnect Google Drive once, then retry."
        if "insufficient" in reason or "permission" in reason:
            return (
                "Google Drive denied this request because the saved connection does not have "
                "the required permission. Open Branding and use ‘Reconnect Google / change permissions’, "
                "then retry. Google detail: " + message
            )
        if "ratelimit" in reason or "userratelimit" in reason or self.status_code == 429:
            return "Google Drive is temporarily rate-limiting requests. Wait a minute and retry with narrower filters."
        if self.status_code == 403:
            if "sorting is not supported" in message.lower() and "fulltext" in message.lower():
                return (
                    "Google Drive does not allow server-side sorting for indexed-content searches. "
                    "The application will retry in relevance order automatically."
                )
            return (
                "Google Drive rejected this request. Clear optional filters and retry. If it still fails, "
                "reconnect Google once. Google detail: " + message
            )
        return f"Google Drive request failed ({self.status_code}): {message}"


def _raise_for_google_error(response: httpx.Response) -> None:
    if response.is_success:
        return
    reason = "google_api_error"
    message = response.text[:500] or response.reason_phrase
    try:
        payload = response.json().get("error", {})
        message = payload.get("message") or message
        details = payload.get("errors") or []
        if details and isinstance(details[0], dict):
            reason = details[0].get("reason") or reason
        elif payload.get("status"):
            reason = str(payload["status"])
    except (ValueError, AttributeError):
        pass
    raise GoogleDriveAPIError(response.status_code, reason, message)


def _google_get(
    db: Session,
    connection: GoogleConnection,
    url: str,
    *,
    params: dict[str, str | int | bool],
    client: httpx.Client | None = None,
) -> dict:
    requester = client or httpx
    token = active_access_token(db, connection)
    response = requester.get(
        url,
        params=params,
        headers={"Authorization": f"Bearer {token}"},
        timeout=45,
    )
    if response.status_code == 401 and connection.encrypted_refresh_token:
        token = _refresh(db, connection)
        response = requester.get(
            url,
            params=params,
            headers={"Authorization": f"Bearer {token}"},
            timeout=45,
        )
    _raise_for_google_error(response)
    return response.json()


def ensure_configured() -> None:
    if not settings.google_client_id or not settings.google_client_secret:
        raise RuntimeError("Google OAuth is not configured. Add GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET to .env")


def build_authorization_url(
    user: User,
    connection: GoogleConnection | None = None,
    *,
    force_consent: bool = False,
) -> str:
    """Build first-time consent or a deliberate reconnect URL.

    A stored refresh token is reused automatically. Consent is requested only
    for a first connection, an explicit reconnect, revoked access, or a scope
    upgrade. Normal app usage never asks the user again.
    """
    ensure_configured()
    state = create_token(str(user.id), "google_oauth_state", 10, {"org": user.organization_id})
    has_refresh_token = bool(connection and connection.encrypted_refresh_token)
    params: dict[str, str] = {
        "client_id": settings.google_client_id,
        "redirect_uri": settings.google_redirect_uri,
        "response_type": "code",
        "scope": settings.google_scopes,
        "access_type": "offline",
        "include_granted_scopes": "true",
        "state": state,
        "login_hint": user.email,
    }
    if force_consent or not has_refresh_token:
        params["prompt"] = "consent"
    return f"{AUTH_URL}?{urlencode(params)}"


def decode_state(state: str) -> tuple[int, int]:
    payload = decode_token(state, "google_oauth_state")
    return int(payload["sub"]), int(payload["org"])


def exchange_code(code: str) -> dict:
    ensure_configured()
    response = httpx.post(
        TOKEN_URL,
        data={
            "client_id": settings.google_client_id,
            "client_secret": settings.google_client_secret,
            "code": code,
            "grant_type": "authorization_code",
            "redirect_uri": settings.google_redirect_uri,
        },
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def fetch_google_email(access_token: str) -> str | None:
    response = httpx.get(
        DRIVE_ABOUT_URL,
        params={"fields": "user(emailAddress,displayName)"},
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=30,
    )
    response.raise_for_status()
    return response.json().get("user", {}).get("emailAddress")


def save_connection(db: Session, user: User, token_data: dict) -> GoogleConnection:
    access_token = token_data["access_token"]
    refresh_token = token_data.get("refresh_token")
    scopes = token_data.get("scope", settings.google_scopes).split()
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=int(token_data.get("expires_in", 3600)))
    email = fetch_google_email(access_token)
    connection = db.query(GoogleConnection).filter(GoogleConnection.user_id == user.id).one_or_none()
    if connection is None:
        connection = GoogleConnection(organization_id=user.organization_id, user_id=user.id, encrypted_access_token="")
        db.add(connection)
    connection.google_email = email
    connection.encrypted_access_token = encrypt_secret(access_token) or ""
    if refresh_token:
        connection.encrypted_refresh_token = encrypt_secret(refresh_token)
    connection.token_expires_at = expires_at
    connection.scopes = scopes
    connection.updated_at = datetime.now(timezone.utc)
    db.flush()
    return connection


def _refresh(db: Session, connection: GoogleConnection) -> str:
    refresh_token = decrypt_secret(connection.encrypted_refresh_token)
    if not refresh_token:
        raise RuntimeError("Google session expired and no refresh token is available. Reconnect Google Drive.")
    response = httpx.post(
        TOKEN_URL,
        data={
            "client_id": settings.google_client_id,
            "client_secret": settings.google_client_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        },
        timeout=30,
    )
    response.raise_for_status()
    data = response.json()
    access_token = data["access_token"]
    connection.encrypted_access_token = encrypt_secret(access_token) or ""
    connection.token_expires_at = datetime.now(timezone.utc) + timedelta(seconds=int(data.get("expires_in", 3600)))
    connection.updated_at = datetime.now(timezone.utc)
    db.flush()
    return access_token


def active_access_token(db: Session, connection: GoogleConnection) -> str:
    if connection.token_expires_at and connection.token_expires_at <= datetime.now(timezone.utc) + timedelta(seconds=60):
        return _refresh(db, connection)
    token = decrypt_secret(connection.encrypted_access_token)
    if not token:
        raise RuntimeError("Google access token is unavailable")
    return token


def escape_drive_query_value(value: str) -> str:
    return value.replace("\\", "\\\\").replace("'", "\\'")


def _utc_literal(value: datetime) -> str:
    normalized = value.astimezone(timezone.utc) if value.tzinfo else value.replace(tzinfo=timezone.utc)
    return normalized.isoformat().replace("+00:00", "Z")


def extract_search_terms(query: str, *, maximum: int = 8) -> list[str]:
    """Normalize English, Hindi, and Hinglish search text into useful terms.

    Filler words are removed, order is preserved, and duplicate terms are
    discarded. The output is intentionally small to keep Drive queries fast.
    """
    normalized_query = " ".join(query.strip().lower().split())
    if normalized_query in MATCH_ALL_PHRASES:
        return []
    raw_terms = re.findall(r"[^\W_]+", normalized_query, flags=re.UNICODE)
    terms: list[str] = []
    for term in raw_terms:
        if len(term) < 2 or term in SEARCH_STOP_WORDS or term in terms:
            continue
        terms.append(term)
        if len(terms) == maximum:
            break
    return terms


def build_drive_query(
    *,
    query: str = "",
    search_mode: str = "name_or_text",
    file_type: str = "all",
    created_after: datetime | None = None,
    created_before: datetime | None = None,
    modified_after: datetime | None = None,
    modified_before: datetime | None = None,
    shared_with_me: bool = False,
    owned_by_me: bool = False,
    include_trashed: bool = False,
) -> str:
    clauses = [] if include_trashed else ["trashed = false"]

    terms = extract_search_terms(query)
    if terms:
        escaped_terms = [escape_drive_query_value(term) for term in terms]
        if search_mode == "name":
            # Requiring every meaningful term prevents irrelevant OR matches.
            clauses.append("(" + " and ".join(f"name contains '{term}'" for term in escaped_terms) + ")")
        elif search_mode == "full_text":
            phrase = escape_drive_query_value(" ".join(terms))
            exact = "fullText contains '\"{}\"'".format(phrase) if len(terms) > 1 else None
            all_terms = "(" + " and ".join(f"fullText contains '{term}'" for term in escaped_terms) + ")"
            clauses.append(f"({exact} or {all_terms})" if exact else all_terms)
        else:
            name_terms = "(" + " and ".join(f"name contains '{term}'" for term in escaped_terms) + ")"
            phrase = escape_drive_query_value(" ".join(terms))
            exact = "fullText contains '\"{}\"'".format(phrase) if len(terms) > 1 else None
            text_terms = "(" + " and ".join(f"fullText contains '{term}'" for term in escaped_terms) + ")"
            text_query = f"({exact} or {text_terms})" if exact else text_terms
            clauses.append(f"({name_terms} or {text_query})")

    if file_type in FILE_TYPE_QUERIES:
        clauses.append(FILE_TYPE_QUERIES[file_type])
    if created_after:
        clauses.append(f"createdTime >= '{_utc_literal(created_after)}'")
    if created_before:
        clauses.append(f"createdTime <= '{_utc_literal(created_before)}'")
    if modified_after:
        clauses.append(f"modifiedTime >= '{_utc_literal(modified_after)}'")
    if modified_before:
        clauses.append(f"modifiedTime <= '{_utc_literal(modified_before)}'")
    if shared_with_me:
        clauses.append("sharedWithMe")
    if owned_by_me:
        clauses.append("'me' in owners")

    return " and ".join(clauses)


def _encode_strategy_token(strategy: str, token: str | None) -> str | None:
    if not token:
        return None
    prefix = "n" if strategy == "name" else "t"
    return f"{prefix}:{token}"


def _decode_strategy_token(token: str | None) -> tuple[str | None, str | None]:
    if not token:
        return None, None
    if token.startswith("n:"):
        return "name", token[2:]
    if token.startswith("t:"):
        return "full_text", token[2:]
    return None, token


def _parse_google_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def record_drive_items(
    db: Session,
    connection: GoogleConnection,
    files: list[dict],
    *,
    source: str = "metadata",
) -> None:
    now = datetime.now(timezone.utc)
    file_ids = [str(item["id"]) for item in files if item.get("id")]
    if not file_ids:
        return
    existing = (
        db.query(DriveItemLedger)
        .filter(
            DriveItemLedger.google_connection_id == connection.id,
            DriveItemLedger.file_id.in_(file_ids),
        )
        .all()
    )
    by_file_id = {item.file_id: item for item in existing}

    for item in files:
        file_id = item.get("id")
        if not file_id:
            continue
        ledger = by_file_id.get(file_id)
        if ledger is None:
            ledger = DriveItemLedger(
                organization_id=connection.organization_id,
                google_connection_id=connection.id,
                file_id=file_id,
                first_seen_at=now,
                last_seen_at=now,
            )
            db.add(ledger)
            by_file_id[file_id] = ledger
        ledger.name = item.get("name") or ledger.name
        ledger.mime_type = item.get("mimeType") or ledger.mime_type
        ledger.owner_snapshot = item.get("owners") or ledger.owner_snapshot or []
        ledger.created_time = _parse_google_datetime(item.get("createdTime")) or ledger.created_time
        ledger.modified_time = _parse_google_datetime(item.get("modifiedTime")) or ledger.modified_time
        ledger.last_known_path = item.get("parents") or ledger.last_known_path or []
        ledger.status = "trashed" if item.get("trashed") else "active"
        ledger.source = source
        ledger.restore_possible = True if item.get("trashed") else None
        ledger.last_seen_at = now
        if ledger.status == "active":
            ledger.removed_detected_at = None
    db.flush()


def _request_drive_page(
    db: Session,
    connection: GoogleConnection,
    *,
    query: str,
    search_mode: str,
    file_type: str,
    created_after: datetime | None,
    created_before: datetime | None,
    modified_after: datetime | None,
    modified_before: datetime | None,
    shared_with_me: bool,
    owned_by_me: bool,
    include_trashed: bool,
    page_size: int,
    page_token: str | None,
    sort_by: str,
    client: httpx.Client | None,
) -> tuple[dict, bool]:
    q = build_drive_query(
        query=query,
        search_mode=search_mode,
        file_type=file_type,
        created_after=created_after,
        created_before=created_before,
        modified_after=modified_after,
        modified_before=modified_before,
        shared_with_me=shared_with_me,
        owned_by_me=owned_by_me,
        include_trashed=include_trashed,
    )
    params: dict[str, str | int | bool] = {
        "pageSize": min(max(page_size, 1), 100),
        "fields": f"nextPageToken,incompleteSearch,files({DRIVE_FILE_FIELDS})",
        "q": q,
        "spaces": "drive",
        "corpora": "user",
        "includeItemsFromAllDrives": True,
        "supportsAllDrives": True,
    }
    uses_full_text = "fullText contains" in q
    sort_applied = not uses_full_text
    if sort_applied:
        params["orderBy"] = SORT_ORDERS.get(sort_by, SORT_ORDERS["modified_desc"])
    if page_token:
        params["pageToken"] = page_token

    try:
        payload = _google_get(db, connection, DRIVE_FILES_URL, params=params, client=client)
    except GoogleDriveAPIError as exc:
        # Defensive compatibility: Google rejects orderBy when a fullText term is
        # present. Never expose this known platform limitation to the user.
        if "sorting is not supported" in exc.google_message.lower() and "orderBy" in params:
            params.pop("orderBy", None)
            sort_applied = False
            payload = _google_get(db, connection, DRIVE_FILES_URL, params=params, client=client)
        else:
            raise
    files = payload.get("files", [])
    # Google returns fullText results in its relevance order. Sorting a single
    # page locally would be misleading because it is not a global sort.
    return {**payload, "files": files}, sort_applied


def search_drive_files(
    db: Session,
    connection: GoogleConnection,
    *,
    query: str = "",
    search_mode: str = "name_or_text",
    file_type: str = "all",
    created_after: datetime | None = None,
    created_before: datetime | None = None,
    modified_after: datetime | None = None,
    modified_before: datetime | None = None,
    shared_with_me: bool = False,
    owned_by_me: bool = False,
    include_trashed: bool = False,
    page_size: int = 50,
    page_token: str | None = None,
    sort_by: str = "modified_desc",
    client: httpx.Client | None = None,
    record_results: bool = True,
) -> dict:
    token_strategy, google_page_token = _decode_strategy_token(page_token)
    effective_mode = token_strategy or search_mode
    strategy = effective_mode

    # Smart mode is intentionally two-stage: filename matches first (fast,
    # sortable and precise), then indexed-content fallback when no name matches.
    if search_mode == "name_or_text" and token_strategy is None and extract_search_terms(query):
        payload, sort_applied = _request_drive_page(
            db, connection, query=query, search_mode="name", file_type=file_type,
            created_after=created_after, created_before=created_before,
            modified_after=modified_after, modified_before=modified_before,
            shared_with_me=shared_with_me, owned_by_me=owned_by_me,
            include_trashed=include_trashed, page_size=page_size, page_token=None,
            sort_by=sort_by, client=client,
        )
        if payload.get("files") or payload.get("nextPageToken"):
            strategy = "name"
        else:
            payload, sort_applied = _request_drive_page(
                db, connection, query=query, search_mode="full_text", file_type=file_type,
                created_after=created_after, created_before=created_before,
                modified_after=modified_after, modified_before=modified_before,
                shared_with_me=shared_with_me, owned_by_me=owned_by_me,
                include_trashed=include_trashed, page_size=page_size, page_token=None,
                sort_by=sort_by, client=client,
            )
            strategy = "full_text"
    else:
        if search_mode == "name_or_text":
            effective_mode = token_strategy or "name"
        payload, sort_applied = _request_drive_page(
            db, connection, query=query, search_mode=effective_mode, file_type=file_type,
            created_after=created_after, created_before=created_before,
            modified_after=modified_after, modified_before=modified_before,
            shared_with_me=shared_with_me, owned_by_me=owned_by_me,
            include_trashed=include_trashed, page_size=page_size, page_token=google_page_token,
            sort_by=sort_by, client=client,
        )
        strategy = effective_mode

    files = payload.get("files", [])
    if record_results:
        record_drive_items(db, connection, files)
    enriched_files = attach_semantic_metadata(files, query=query)
    return {
        "files": enriched_files,
        "next_page_token": _encode_strategy_token(strategy, payload.get("nextPageToken")),
        "incomplete_search": bool(payload.get("incompleteSearch", False)),
        "search_strategy": strategy,
        "sort_applied": sort_applied,
    }


def list_drive_files(db: Session, connection: GoogleConnection, page_size: int = 50) -> list[dict]:
    result = search_drive_files(db, connection, page_size=page_size, sort_by="created_desc")
    return result["files"]


def fetch_all_drive_files(
    db: Session,
    connection: GoogleConnection,
    *,
    maximum: int = 10_000,
    **filters,
) -> list[dict]:
    items: list[dict] = []
    page_token: str | None = None
    with httpx.Client(timeout=45) as client:
        while len(items) < maximum:
            result = search_drive_files(
                db,
                connection,
                page_size=min(100, maximum - len(items)),
                page_token=page_token,
                client=client,
                **filters,
            )
            items.extend(result["files"])
            page_token = result["next_page_token"]
            if not page_token:
                break
    return items


def initialize_change_tracking(db: Session, connection: GoogleConnection) -> dict:
    token = active_access_token(db, connection)
    # Snapshot the currently visible Drive before starting the future change cursor.
    baseline = fetch_all_drive_files(db, connection, maximum=10_000, sort_by="created_desc")
    response = httpx.get(
        DRIVE_START_PAGE_TOKEN_URL,
        params={"supportsAllDrives": True},
        headers={"Authorization": f"Bearer {token}"},
        timeout=30,
    )
    response.raise_for_status()
    now = datetime.now(timezone.utc)
    connection.changes_page_token = response.json()["startPageToken"]
    connection.tracking_started_at = now
    connection.last_synced_at = now
    db.flush()
    return {
        "initialized": True,
        "processed_changes": 0,
        "active_items": len(baseline),
        "trashed_items": 0,
        "removed_or_inaccessible_items": 0,
        "tracking_started_at": connection.tracking_started_at,
        "last_synced_at": connection.last_synced_at,
    }


def sync_drive_changes(db: Session, connection: GoogleConnection, *, max_pages: int = 25) -> dict:
    if not connection.changes_page_token:
        return initialize_change_tracking(db, connection)

    token = active_access_token(db, connection)
    page_token = connection.changes_page_token
    processed = active = trashed = removed = 0
    new_start_token: str | None = None

    for _ in range(max_pages):
        response = httpx.get(
            DRIVE_CHANGES_URL,
            params={
                "pageToken": page_token,
                "pageSize": 100,
                "spaces": "drive",
                "includeItemsFromAllDrives": True,
                "supportsAllDrives": True,
                "fields": f"nextPageToken,newStartPageToken,changes(fileId,removed,file({DRIVE_FILE_FIELDS}))",
            },
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        response.raise_for_status()
        payload = response.json()
        now = datetime.now(timezone.utc)

        for change in payload.get("changes", []):
            processed += 1
            file_id = change.get("fileId")
            file_data = change.get("file") or {}
            if not file_id:
                continue
            if change.get("removed"):
                ledger = (
                    db.query(DriveItemLedger)
                    .filter(
                        DriveItemLedger.google_connection_id == connection.id,
                        DriveItemLedger.file_id == file_id,
                    )
                    .one_or_none()
                )
                if ledger is None:
                    ledger = DriveItemLedger(
                        organization_id=connection.organization_id,
                        google_connection_id=connection.id,
                        file_id=file_id,
                        first_seen_at=now,
                        last_seen_at=now,
                    )
                    db.add(ledger)
                ledger.status = "removed_or_inaccessible"
                ledger.source = "changes_api"
                ledger.restore_possible = None
                ledger.removed_detected_at = now
                ledger.last_seen_at = now
                ledger.details = {
                    **(ledger.details or {}),
                    "classification_note": "Google reports removed when an item is deleted or access is lost; permanent deletion is not assumed.",
                }
                removed += 1
            else:
                record_drive_items(db, connection, [file_data], source="changes_api")
                if file_data.get("trashed"):
                    trashed += 1
                else:
                    active += 1

        next_token = payload.get("nextPageToken")
        new_start_token = payload.get("newStartPageToken") or new_start_token
        if next_token:
            page_token = next_token
            connection.changes_page_token = page_token
            continue
        break

    if new_start_token:
        connection.changes_page_token = new_start_token
    connection.last_synced_at = datetime.now(timezone.utc)
    db.flush()
    return {
        "initialized": False,
        "processed_changes": processed,
        "active_items": active,
        "trashed_items": trashed,
        "removed_or_inaccessible_items": removed,
        "tracking_started_at": connection.tracking_started_at,
        "last_synced_at": connection.last_synced_at,
    }
