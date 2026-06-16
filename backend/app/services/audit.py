from fastapi import Request
from sqlalchemy.orm import Session
from app.models import AuditLog, User

def write_audit(
    db: Session,
    *,
    organization_id: int,
    action: str,
    actor: User | None = None,
    target_type: str | None = None,
    target_id: str | None = None,
    details: dict | None = None,
    request: Request | None = None,
) -> AuditLog:
    log = AuditLog(
        organization_id=organization_id,
        actor_user_id=actor.id if actor else None,
        action=action,
        target_type=target_type,
        target_id=target_id,
        details=details or {},
        ip_address=request.client.host if request and request.client else None,
        user_agent=request.headers.get("user-agent") if request else None,
    )
    db.add(log)
    db.flush()
    return log
