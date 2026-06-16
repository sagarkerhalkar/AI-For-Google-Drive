from __future__ import annotations

from collections import Counter

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.db import get_db
from app.models import DriveContentIndex, DriveItemLedger, GoogleConnection, User
from app.schemas import AnalyticsBucket, ContentIndexStatus, SmartAnalyticsSummary
from app.services.audit import write_audit
from app.services.content_intelligence import index_drive_file
from app.services.multilingual import classify_drive_item

router = APIRouter(prefix="/intelligence", tags=["content-intelligence"])
CONTENT_SCOPE = "https://www.googleapis.com/auth/drive.readonly"
SUPPORTED_MIME = {
    "application/pdf",
    "application/vnd.google-apps.document",
    "application/vnd.google-apps.spreadsheet",
    "application/vnd.google-apps.presentation",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "text/plain",
    "text/csv",
    "application/json",
}


def _connection(db: Session, user: User) -> GoogleConnection:
    connection = db.query(GoogleConnection).filter(GoogleConnection.user_id == user.id).one_or_none()
    if connection is None:
        raise HTTPException(status_code=409, detail="Connect Google Drive first")
    return connection


def _buckets(counter: Counter[str], maximum: int = 12) -> list[AnalyticsBucket]:
    return [AnalyticsBucket(label=label, count=count) for label, count in counter.most_common(maximum) if label]


@router.get("/status", response_model=ContentIndexStatus)
def status(
    user: User = Depends(require_permission("google.files.view")),
    db: Session = Depends(get_db),
) -> ContentIndexStatus:
    connection = _connection(db, user)
    rows = db.query(DriveContentIndex).filter(DriveContentIndex.google_connection_id == connection.id).all()
    supported = db.query(DriveItemLedger).filter(
        DriveItemLedger.google_connection_id == connection.id,
        DriveItemLedger.status == "active",
        DriveItemLedger.mime_type.in_(SUPPORTED_MIME),
    ).count()
    return ContentIndexStatus(
        indexed=sum(row.status == "indexed" for row in rows),
        failed=sum(row.status == "failed" for row in rows),
        pending=sum(row.status == "pending" for row in rows),
        total_supported=supported,
        scope_upgrade_required=CONTENT_SCOPE not in (connection.scopes or []),
    )


@router.post("/index", response_model=ContentIndexStatus)
def build_index(
    request: Request,
    limit: int = Query(default=10, ge=1, le=50),
    user: User = Depends(require_permission("google.files.view")),
    db: Session = Depends(get_db),
) -> ContentIndexStatus:
    connection = _connection(db, user)
    if CONTENT_SCOPE not in (connection.scopes or []):
        raise HTTPException(status_code=409, detail="Reconnect Google once to add drive.readonly content access")
    existing = {
        row.file_id: row
        for row in db.query(DriveContentIndex).filter(DriveContentIndex.google_connection_id == connection.id).all()
    }
    ledger = db.query(DriveItemLedger).filter(
        DriveItemLedger.google_connection_id == connection.id,
        DriveItemLedger.status == "active",
        DriveItemLedger.mime_type.in_(SUPPORTED_MIME),
    ).order_by(DriveItemLedger.modified_time.desc()).limit(5000).all()
    processed = 0
    for row in ledger:
        old = existing.get(row.file_id)
        if old and old.status == "indexed" and old.source_modified_time == row.modified_time:
            continue
        owner = (row.owner_snapshot or [{}])[0] if row.owner_snapshot else {}
        index_drive_file(db, connection, {
            "id": row.file_id,
            "name": row.name or "Unnamed",
            "mimeType": row.mime_type or "application/octet-stream",
            "modifiedTime": row.modified_time.isoformat() if row.modified_time else None,
            "owners": [owner] if owner else [],
        })
        processed += 1
        if processed >= limit:
            break
    write_audit(
        db,
        organization_id=user.organization_id,
        actor=user,
        action="content_index.batch",
        target_type="drive_content_index",
        details={"processed": processed, "limit": limit},
        request=request,
    )
    db.commit()
    return status(user=user, db=db)


@router.get("/analytics", response_model=SmartAnalyticsSummary)
def analytics(
    user: User = Depends(require_permission("analytics.view")),
    db: Session = Depends(get_db),
) -> SmartAnalyticsSummary:
    connection = _connection(db, user)
    indexes = db.query(DriveContentIndex).filter(
        DriveContentIndex.google_connection_id == connection.id,
        DriveContentIndex.status == "indexed",
    ).all()
    ledger = db.query(DriveItemLedger).filter(
        DriveItemLedger.google_connection_id == connection.id,
        DriveItemLedger.status == "active",
    ).all()

    categories: Counter[str] = Counter()
    subjects: Counter[str] = Counter()
    topics: Counter[str] = Counter()
    languages: Counter[str] = Counter()
    months: Counter[str] = Counter()
    indexed_ids = {row.file_id for row in indexes}

    for row in indexes:
        if row.category:
            categories[row.category] += 1
        if row.subject:
            subjects[row.subject] += 1
        if row.topic:
            topics[row.topic] += 1
        if row.language:
            languages[row.language] += 1
        if row.source_modified_time:
            months[row.source_modified_time.strftime("%Y-%m")] += 1

    for row in ledger:
        if row.file_id in indexed_ids:
            continue
        labels = classify_drive_item({"name": row.name or "", "mimeType": row.mime_type or ""})
        categories[labels.category] += 1
        if labels.subject:
            subjects[labels.subject] += 1
        if labels.topic:
            topics[labels.topic] += 1
        languages[labels.language] += 1
        if row.created_time:
            months[row.created_time.strftime("%Y-%m")] += 1

    return SmartAnalyticsSummary(
        categories=_buckets(categories),
        subjects=_buckets(subjects),
        topics=_buckets(topics),
        languages=_buckets(languages),
        months=_buckets(months, 18),
        indexed_files=len(indexes),
        metadata_files=len(ledger),
    )
