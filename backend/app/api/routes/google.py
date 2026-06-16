from __future__ import annotations

import csv
from datetime import datetime
from io import BytesIO, StringIO
from urllib.parse import quote
from xml.sax.saxutils import escape

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import RedirectResponse, StreamingResponse
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Table, TableStyle
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_permission
from app.core.config import settings
from app.db import get_db
from app.models import GoogleConnection, User
from app.schemas import (
    AuthorizationUrlResponse,
    ChangeSyncResponse,
    DriveFile,
    DriveSearchResponse,
    GoogleStatus,
    MessageResponse,
)
from app.services.audit import write_audit
from app.services.google import (
    build_authorization_url,
    decode_state,
    exchange_code,
    fetch_all_drive_files,
    GoogleDriveAPIError,
    list_drive_files,
    save_connection,
    search_drive_files,
    sync_drive_changes,
)

router = APIRouter(prefix="/google", tags=["google-drive"])


def _connection_or_409(db: Session, user: User) -> GoogleConnection:
    connection = db.query(GoogleConnection).filter(GoogleConnection.user_id == user.id).one_or_none()
    if connection is None:
        raise HTTPException(status_code=409, detail="Connect Google Drive first")
    return connection


def _validate_ranges(
    created_after: datetime | None,
    created_before: datetime | None,
    modified_after: datetime | None,
    modified_before: datetime | None,
) -> None:
    if created_after and created_before and created_after > created_before:
        raise HTTPException(status_code=422, detail="Created-after date must be earlier than created-before date")
    if modified_after and modified_before and modified_after > modified_before:
        raise HTTPException(status_code=422, detail="Modified-after date must be earlier than modified-before date")


def _validate_filter_combination(shared_with_me: bool, owned_by_me: bool) -> None:
    if shared_with_me and owned_by_me:
        raise HTTPException(
            status_code=422,
            detail=(
                "‘Shared with me’ and ‘Owned by me’ cannot be selected together. "
                "Choose one ownership filter or clear both to search the complete permitted Drive."
            ),
        )


def _raise_drive_http_error(exc: Exception) -> None:
    if isinstance(exc, GoogleDriveAPIError):
        status = 403 if exc.status_code in {401, 403} else 502
        raise HTTPException(status_code=status, detail=str(exc)) from exc
    raise HTTPException(status_code=502, detail=str(exc)) from exc


def _export_rows(files: list[dict]) -> list[list[str]]:
    rows: list[list[str]] = []
    for item in files:
        owners = item.get("owners") or []
        owner = owners[0] if owners else {}
        sharing_user = item.get("sharingUser") or {}
        modifier = item.get("lastModifyingUser") or {}
        rows.append(
            [
                item.get("name", ""),
                item.get("mimeType", ""),
                item.get("createdTime", ""),
                item.get("modifiedTime", ""),
                owner.get("displayName") or owner.get("emailAddress") or "",
                owner.get("emailAddress") or "",
                "Yes" if item.get("ownedByMe") else "No",
                "Yes" if item.get("shared") else "No",
                item.get("sharedWithMeTime", "") or "",
                sharing_user.get("displayName") or sharing_user.get("emailAddress") or "",
                modifier.get("displayName") or modifier.get("emailAddress") or "",
                item.get("size", "") or "",
                item.get("driveId", "") or "My Drive",
                "/".join(item.get("parents") or []),
                item.get("webViewLink", "") or "",
                "Yes" if item.get("trashed") else "No",
            ]
        )
    return rows


EXPORT_HEADERS = [
    "Name",
    "MIME type",
    "Created / uploaded time",
    "Last modified time",
    "Owner name",
    "Owner email",
    "Owned by me",
    "Shared",
    "Shared with me time",
    "Shared by",
    "Last modified by",
    "Size bytes",
    "Drive",
    "Parent IDs",
    "Drive link",
    "Trashed",
]


@router.get("/status", response_model=GoogleStatus)
def status(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> GoogleStatus:
    connection = db.query(GoogleConnection).filter(GoogleConnection.user_id == user.id).one_or_none()
    if connection is None:
        return GoogleStatus(connected=False)
    return GoogleStatus(
        connected=True,
        google_email=connection.google_email,
        scopes=connection.scopes,
        updated_at=connection.updated_at,
        consent_persisted=bool(connection.encrypted_refresh_token),
        tracking_started_at=connection.tracking_started_at,
        last_synced_at=connection.last_synced_at,
    )


@router.post("/authorization-url", response_model=AuthorizationUrlResponse)
def authorization_url(
    force_consent: bool = Query(default=False),
    user: User = Depends(require_permission("google.connect")),
    db: Session = Depends(get_db),
) -> AuthorizationUrlResponse:
    try:
        connection = db.query(GoogleConnection).filter(GoogleConnection.user_id == user.id).one_or_none()
        return AuthorizationUrlResponse(
            authorization_url=build_authorization_url(user, connection, force_consent=force_consent)
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/callback")
def callback(code: str, state: str, request: Request, db: Session = Depends(get_db)):
    try:
        user_id, organization_id = decode_state(state)
        user = (
            db.query(User)
            .filter(User.id == user_id, User.organization_id == organization_id, User.is_active.is_(True))
            .one_or_none()
        )
        if user is None:
            raise HTTPException(status_code=400, detail="OAuth user is unavailable")
        token_data = exchange_code(code)
        connection = save_connection(db, user, token_data)
        write_audit(
            db,
            organization_id=user.organization_id,
            actor=user,
            action="google.connected",
            target_type="google_account",
            target_id=connection.google_email,
            details={"consent_persisted": bool(connection.encrypted_refresh_token), "scopes": connection.scopes},
            request=request,
        )
        db.commit()
        return RedirectResponse(f"{settings.web_origin}/?google=connected")
    except Exception as exc:
        message = quote(str(exc)[:300])
        return RedirectResponse(f"{settings.web_origin}/?google=error&message={message}")


@router.delete("/connection", response_model=MessageResponse)
def disconnect(
    request: Request,
    user: User = Depends(require_permission("google.connect")),
    db: Session = Depends(get_db),
) -> MessageResponse:
    connection = db.query(GoogleConnection).filter(GoogleConnection.user_id == user.id).one_or_none()
    if connection:
        email = connection.google_email
        db.delete(connection)
        write_audit(
            db,
            organization_id=user.organization_id,
            actor=user,
            action="google.disconnected",
            target_type="google_account",
            target_id=email,
            request=request,
        )
        db.commit()
    return MessageResponse(message="Google Drive disconnected")


@router.get("/files", response_model=list[DriveFile])
def files(
    page_size: int = Query(default=50, ge=1, le=100),
    user: User = Depends(require_permission("google.files.view")),
    db: Session = Depends(get_db),
) -> list[DriveFile]:
    connection = _connection_or_409(db, user)
    try:
        items = list_drive_files(db, connection, page_size)
        db.commit()
        return [DriveFile(**item) for item in items]
    except (RuntimeError, httpx.HTTPError) as exc:
        db.rollback()
        _raise_drive_http_error(exc)


@router.get("/search", response_model=DriveSearchResponse)
def search(
    request: Request,
    query: str = Query(default="", max_length=200),
    search_mode: str = Query(default="name_or_text", pattern="^(name|full_text|name_or_text)$"),
    file_type: str = Query(default="all", pattern="^(all|folder|pdf|document|sheet|presentation|image|video|audio|archive)$"),
    created_after: datetime | None = None,
    created_before: datetime | None = None,
    modified_after: datetime | None = None,
    modified_before: datetime | None = None,
    shared_with_me: bool = False,
    owned_by_me: bool = False,
    include_trashed: bool = False,
    page_size: int = Query(default=50, ge=1, le=100),
    page_token: str | None = Query(default=None, max_length=2000),
    sort_by: str = Query(default="created_desc", pattern="^(modified_desc|modified_asc|created_desc|created_asc|name)$"),
    user: User = Depends(require_permission("google.files.view")),
    db: Session = Depends(get_db),
) -> DriveSearchResponse:
    _validate_ranges(created_after, created_before, modified_after, modified_before)
    _validate_filter_combination(shared_with_me, owned_by_me)
    connection = _connection_or_409(db, user)

    try:
        result = search_drive_files(
            db,
            connection,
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
            page_size=page_size,
            page_token=page_token,
            sort_by=sort_by,
        )
        write_audit(
            db,
            organization_id=user.organization_id,
            actor=user,
            action="google.search",
            target_type="google_drive",
            target_id=connection.google_email,
            details={
                "query_present": bool(query.strip()),
                "query_length": len(query.strip()),
                "search_mode": search_mode,
                "file_type": file_type,
                "shared_with_me": shared_with_me,
                "owned_by_me": owned_by_me,
                "include_trashed": include_trashed,
                "sort_by": sort_by,
                "result_count": len(result["files"]),
                "continued_page": bool(page_token),
            },
            request=request,
        )
        db.commit()
        return DriveSearchResponse(**result)
    except (RuntimeError, httpx.HTTPError) as exc:
        db.rollback()
        _raise_drive_http_error(exc)


@router.get("/export")
def export_drive_inventory(
    request: Request,
    format: str = Query(default="xlsx", pattern="^(xlsx|pdf|csv)$"),
    query: str = Query(default="", max_length=200),
    search_mode: str = Query(default="name_or_text", pattern="^(name|full_text|name_or_text)$"),
    file_type: str = Query(default="all", pattern="^(all|folder|pdf|document|sheet|presentation|image|video|audio|archive)$"),
    created_after: datetime | None = None,
    created_before: datetime | None = None,
    modified_after: datetime | None = None,
    modified_before: datetime | None = None,
    shared_with_me: bool = False,
    owned_by_me: bool = False,
    include_trashed: bool = False,
    sort_by: str = Query(default="created_desc", pattern="^(modified_desc|modified_asc|created_desc|created_asc|name)$"),
    user: User = Depends(require_permission("google.files.export")),
    db: Session = Depends(get_db),
):
    _validate_ranges(created_after, created_before, modified_after, modified_before)
    _validate_filter_combination(shared_with_me, owned_by_me)
    connection = _connection_or_409(db, user)
    try:
        files = fetch_all_drive_files(
            db,
            connection,
            maximum=10_000,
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
            sort_by=sort_by,
        )
        rows = _export_rows(files)
        filename_base = f"drive-inventory-{datetime.now().strftime('%Y%m%d-%H%M%S')}"

        if format == "xlsx":
            workbook = Workbook()
            sheet = workbook.active
            sheet.title = "Drive Inventory"
            sheet.append(EXPORT_HEADERS)
            for cell in sheet[1]:
                cell.font = Font(bold=True)
                cell.alignment = Alignment(wrap_text=True)
            for row in rows:
                sheet.append(row)
            sheet.freeze_panes = "A2"
            sheet.auto_filter.ref = sheet.dimensions
            widths = [38, 28, 24, 24, 24, 28, 14, 10, 24, 24, 24, 16, 18, 28, 42, 10]
            for index, width in enumerate(widths, start=1):
                sheet.column_dimensions[chr(64 + index) if index <= 26 else "A"].width = width
            buffer = BytesIO()
            workbook.save(buffer)
            buffer.seek(0)
            media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            response = StreamingResponse(buffer, media_type=media_type)
            response.headers["Content-Disposition"] = f'attachment; filename="{filename_base}.xlsx"'
        elif format == "csv":
            text = StringIO()
            writer = csv.writer(text)
            writer.writerow(EXPORT_HEADERS)
            writer.writerows(rows)
            payload = BytesIO(text.getvalue().encode("utf-8-sig"))
            response = StreamingResponse(payload, media_type="text/csv; charset=utf-8")
            response.headers["Content-Disposition"] = f'attachment; filename="{filename_base}.csv"'
        else:
            buffer = BytesIO()
            doc = SimpleDocTemplate(
                buffer,
                pagesize=landscape(A4),
                leftMargin=8 * mm,
                rightMargin=8 * mm,
                topMargin=8 * mm,
                bottomMargin=8 * mm,
            )
            styles = getSampleStyleSheet()
            compact_headers = ["Name", "Type", "Created", "Modified", "Owner", "Owned", "Shared", "Size"]
            compact_rows = []
            for row in rows:
                compact_rows.append([Paragraph(escape(str(value)), styles["BodyText"]) for value in [row[0], row[1], row[2], row[3], row[4], row[6], row[7], row[11]]])
            table = Table([compact_headers, *compact_rows], repeatRows=1, colWidths=[55*mm, 36*mm, 34*mm, 34*mm, 42*mm, 16*mm, 16*mm, 22*mm])
            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2a44")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#d1d5db")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f7fb")]),
                ("LEFTPADDING", (0, 0), (-1, -1), 3),
                ("RIGHTPADDING", (0, 0), (-1, -1), 3),
            ]))
            doc.build([Paragraph("AI for Google Drive — Inventory Report", styles["Title"]), table])
            buffer.seek(0)
            response = StreamingResponse(buffer, media_type="application/pdf")
            response.headers["Content-Disposition"] = f'attachment; filename="{filename_base}.pdf"'

        write_audit(
            db,
            organization_id=user.organization_id,
            actor=user,
            action="google.inventory.exported",
            target_type="google_drive",
            target_id=connection.google_email,
            details={"format": format, "row_count": len(files)},
            request=request,
        )
        db.commit()
        return response
    except (RuntimeError, httpx.HTTPError) as exc:
        db.rollback()
        _raise_drive_http_error(exc)


@router.post("/sync-changes", response_model=ChangeSyncResponse)
def sync_changes(
    request: Request,
    user: User = Depends(require_permission("google.files.view")),
    db: Session = Depends(get_db),
) -> ChangeSyncResponse:
    connection = _connection_or_409(db, user)
    try:
        result = sync_drive_changes(db, connection)
        write_audit(
            db,
            organization_id=user.organization_id,
            actor=user,
            action="google.changes.synced",
            target_type="google_drive",
            target_id=connection.google_email,
            details={
                "initialized": result["initialized"],
                "processed_changes": result["processed_changes"],
                "removed_or_inaccessible_items": result["removed_or_inaccessible_items"],
            },
            request=request,
        )
        db.commit()
        return ChangeSyncResponse(**result)
    except (RuntimeError, httpx.HTTPError) as exc:
        db.rollback()
        _raise_drive_http_error(exc)
