from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.config import settings
from app.core.permissions import ROLE_PERMISSIONS, effective_permissions
from app.core.security import generate_reset_token, hash_password, hash_reset_token
from app.db import get_db
from app.models import AuditLog, DriveItemLedger, GoogleConnection, Organization, PasswordResetToken, User
from app.schemas import (
    AuditOut,
    BrandingSettings,
    DashboardSummary,
    DriveLedgerOut,
    MessageResponse,
    UserCreate,
    UserOut,
    UserStatusUpdate,
)
from app.services.audit import write_audit

router = APIRouter(prefix="/admin", tags=["administration"])


def _default_branding(org: Organization | None) -> BrandingSettings:
    settings_data = (org.settings if org else {}) or {}
    branding = settings_data.get("branding") or {}
    return BrandingSettings(**branding)


@router.get("/summary", response_model=DashboardSummary)
def summary(
    user: User = Depends(require_permission("organization.view")),
    db: Session = Depends(get_db),
) -> DashboardSummary:
    org = db.get(Organization, user.organization_id)
    return DashboardSummary(
        organization_name=org.name if org else "Unknown",
        total_users=db.query(func.count(User.id)).filter(User.organization_id == user.organization_id).scalar() or 0,
        active_users=(
            db.query(func.count(User.id))
            .filter(User.organization_id == user.organization_id, User.is_active.is_(True))
            .scalar()
            or 0
        ),
        google_connections=(
            db.query(func.count(GoogleConnection.id))
            .filter(GoogleConnection.organization_id == user.organization_id)
            .scalar()
            or 0
        ),
        audit_events=(
            db.query(func.count(AuditLog.id))
            .filter(AuditLog.organization_id == user.organization_id)
            .scalar()
            or 0
        ),
        tracked_drive_items=(
            db.query(func.count(DriveItemLedger.id))
            .filter(DriveItemLedger.organization_id == user.organization_id)
            .scalar()
            or 0
        ),
        deletion_footprints=(
            db.query(func.count(DriveItemLedger.id))
            .filter(
                DriveItemLedger.organization_id == user.organization_id,
                DriveItemLedger.status.in_(["trashed", "removed_or_inaccessible", "permanently_deleted"]),
            )
            .scalar()
            or 0
        ),
    )


@router.get("/branding", response_model=BrandingSettings)
def get_branding(
    user: User = Depends(require_permission("organization.view")),
    db: Session = Depends(get_db),
) -> BrandingSettings:
    return _default_branding(db.get(Organization, user.organization_id))


@router.put("/branding", response_model=BrandingSettings)
def update_branding(
    payload: BrandingSettings,
    request: Request,
    actor: User = Depends(require_permission("settings.manage")),
    db: Session = Depends(get_db),
) -> BrandingSettings:
    org = db.get(Organization, actor.organization_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation not found")
    current = dict(org.settings or {})
    current["branding"] = payload.model_dump()
    org.settings = current
    write_audit(
        db,
        organization_id=actor.organization_id,
        actor=actor,
        action="organization.branding.updated",
        target_type="organization",
        target_id=str(org.id),
        details={
            "app_name": payload.app_name,
            "accent_color": payload.accent_color,
            "logo_updated": bool(payload.logo_data_url),
            "product_creator": payload.product_creator,
        },
        request=request,
    )
    db.commit()
    return payload


@router.get("/roles")
def roles(user: User = Depends(require_permission("users.view"))) -> dict:
    return {name: sorted(perms) for name, perms in ROLE_PERMISSIONS.items()}


@router.get("/users", response_model=list[UserOut])
def list_users(
    user: User = Depends(require_permission("users.view")),
    db: Session = Depends(get_db),
) -> list[UserOut]:
    users = (
        db.query(User)
        .filter(User.organization_id == user.organization_id)
        .order_by(User.created_at.desc())
        .all()
    )
    return [UserOut.model_validate(item) for item in users]


@router.post("/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    request: Request,
    actor: User = Depends(require_permission("users.manage")),
    db: Session = Depends(get_db),
) -> UserOut:
    if payload.role not in ROLE_PERMISSIONS:
        raise HTTPException(status_code=400, detail="Unknown role")
    if actor.role != "super_admin" and payload.role in {"super_admin"}:
        raise HTTPException(status_code=403, detail="Only a super administrator can create this role")
    if actor.role != "super_admin":
        actor_permissions = effective_permissions(actor.role, actor.custom_permissions)
        requested_permissions = effective_permissions(payload.role, payload.custom_permissions)
        if "*" in requested_permissions or not requested_permissions.issubset(actor_permissions):
            raise HTTPException(status_code=403, detail="You cannot grant permissions greater than your own")
    if db.query(User).filter(User.email == payload.email.lower()).first():
        raise HTTPException(status_code=409, detail="Email is already registered")
    user = User(
        organization_id=actor.organization_id,
        email=payload.email.lower(),
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
        role=payload.role,
        custom_permissions=payload.custom_permissions,
        personal_ai_profile={"preferred_language": "auto"},
        must_change_password=payload.must_change_password,
    )
    db.add(user)
    db.flush()
    write_audit(
        db,
        organization_id=actor.organization_id,
        actor=actor,
        action="admin.user.created",
        target_type="user",
        target_id=str(user.id),
        details={"email": user.email, "role": user.role},
        request=request,
    )
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.patch("/users/{user_id}/status", response_model=UserOut)
def update_status(
    user_id: int,
    payload: UserStatusUpdate,
    request: Request,
    actor: User = Depends(require_permission("users.manage")),
    db: Session = Depends(get_db),
) -> UserOut:
    target = (
        db.query(User)
        .filter(User.id == user_id, User.organization_id == actor.organization_id)
        .one_or_none()
    )
    if target is None:
        raise HTTPException(status_code=404, detail="User not found")
    if target.id == actor.id and not payload.is_active:
        raise HTTPException(status_code=400, detail="You cannot disable your own account")
    target.is_active = payload.is_active
    write_audit(
        db,
        organization_id=actor.organization_id,
        actor=actor,
        action="admin.user.status_changed",
        target_type="user",
        target_id=str(target.id),
        details={"is_active": payload.is_active},
        request=request,
    )
    db.commit()
    db.refresh(target)
    return UserOut.model_validate(target)


@router.post("/users/{user_id}/reset-password", response_model=MessageResponse)
def admin_reset(
    user_id: int,
    request: Request,
    actor: User = Depends(require_permission("users.manage")),
    db: Session = Depends(get_db),
) -> MessageResponse:
    target = (
        db.query(User)
        .filter(User.id == user_id, User.organization_id == actor.organization_id)
        .one_or_none()
    )
    if target is None:
        raise HTTPException(status_code=404, detail="User not found")
    raw_token = generate_reset_token()
    db.add(
        PasswordResetToken(
            user_id=target.id,
            token_hash=hash_reset_token(raw_token),
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=settings.reset_token_expire_minutes),
        )
    )
    write_audit(
        db,
        organization_id=actor.organization_id,
        actor=actor,
        action="admin.user.password_reset_issued",
        target_type="user",
        target_id=str(target.id),
        request=request,
    )
    db.commit()
    return MessageResponse(
        message="Password reset token created",
        development_token=raw_token if settings.is_development else None,
    )


@router.get("/audit", response_model=list[AuditOut])
def audit_logs(
    limit: int = Query(100, ge=1, le=500),
    user: User = Depends(require_permission("audit.view")),
    db: Session = Depends(get_db),
) -> list[AuditOut]:
    logs = (
        db.query(AuditLog)
        .filter(AuditLog.organization_id == user.organization_id)
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
        .all()
    )
    return [AuditOut.model_validate(item) for item in logs]


@router.get("/drive-ledger", response_model=list[DriveLedgerOut])
def drive_ledger(
    status_filter: str | None = Query(default=None, alias="status", max_length=40),
    limit: int = Query(default=250, ge=1, le=1000),
    user: User = Depends(require_permission("drive.ledger.view")),
    db: Session = Depends(get_db),
) -> list[DriveLedgerOut]:
    query = db.query(DriveItemLedger).filter(DriveItemLedger.organization_id == user.organization_id)
    if user.role not in {"super_admin", "org_admin", "auditor"}:
        connection_ids = [
            item.id
            for item in db.query(GoogleConnection).filter(GoogleConnection.user_id == user.id).all()
        ]
        query = query.filter(DriveItemLedger.google_connection_id.in_(connection_ids or [-1]))
    if status_filter:
        query = query.filter(DriveItemLedger.status == status_filter)
    items = query.order_by(DriveItemLedger.last_seen_at.desc()).limit(limit).all()
    return [DriveLedgerOut.model_validate(item) for item in items]
