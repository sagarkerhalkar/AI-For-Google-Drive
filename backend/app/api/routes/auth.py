from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.security import create_access_token, generate_reset_token, hash_password, hash_reset_token, verify_password
from app.db import get_db
from app.models import PasswordResetToken, User
from app.schemas import ChangePasswordRequest, LoginRequest, MessageResponse, PasswordResetConfirm, PasswordResetRequest, PersonalAIProfileUpdate, TokenResponse, UserOut
from app.services.audit import write_audit
from app.api.deps import get_current_user

router = APIRouter(prefix="/auth", tags=["authentication"])

@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.query(User).filter(User.email == payload.email.lower()).one_or_none()
    if user is None or not verify_password(payload.password, user.password_hash) or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password")
    user.last_login_at = datetime.now(timezone.utc)
    write_audit(db, organization_id=user.organization_id, actor=user, action="auth.login", target_type="user", target_id=str(user.id), request=request)
    db.commit()
    return TokenResponse(access_token=create_access_token(user.id, user.organization_id), user=UserOut.model_validate(user))

@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(user)


@router.put("/me/ai-profile", response_model=UserOut)
def update_ai_profile(
    payload: PersonalAIProfileUpdate,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOut:
    user.personal_ai_profile = payload.model_dump(exclude_none=True)
    write_audit(
        db,
        organization_id=user.organization_id,
        actor=user,
        action="ai.profile.updated",
        target_type="user",
        target_id=str(user.id),
        details={"preferred_language": payload.preferred_language, "approved_fact_count": len(payload.approved_facts)},
        request=request,
    )
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)

@router.post("/change-password", response_model=MessageResponse)
def change_password(payload: ChangePasswordRequest, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> MessageResponse:
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    user.password_hash = hash_password(payload.new_password)
    user.must_change_password = False
    write_audit(db, organization_id=user.organization_id, actor=user, action="auth.password.changed", target_type="user", target_id=str(user.id), request=request)
    db.commit()
    return MessageResponse(message="Password changed successfully")

@router.post("/request-password-reset", response_model=MessageResponse)
def request_reset(payload: PasswordResetRequest, request: Request, db: Session = Depends(get_db)) -> MessageResponse:
    user = db.query(User).filter(User.email == payload.email.lower(), User.is_active.is_(True)).one_or_none()
    raw_token = None
    if user:
        raw_token = generate_reset_token()
        token = PasswordResetToken(
            user_id=user.id,
            token_hash=hash_reset_token(raw_token),
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=settings.reset_token_expire_minutes),
        )
        db.add(token)
        write_audit(db, organization_id=user.organization_id, actor=user, action="auth.password_reset.requested", target_type="user", target_id=str(user.id), request=request)
        db.commit()
    return MessageResponse(
        message="If the account exists, a password reset token has been created.",
        development_token=raw_token if settings.is_development else None,
    )

@router.post("/reset-password", response_model=MessageResponse)
def reset_password(payload: PasswordResetConfirm, request: Request, db: Session = Depends(get_db)) -> MessageResponse:
    token = db.query(PasswordResetToken).filter(PasswordResetToken.token_hash == hash_reset_token(payload.token)).one_or_none()
    now = datetime.now(timezone.utc)
    expires_at = None
    if token is not None:
        expires_at = token.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
    if token is None or token.used_at is not None or expires_at <= now:
        raise HTTPException(status_code=400, detail="Reset token is invalid or expired")
    user = db.get(User, token.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=400, detail="Account is unavailable")
    user.password_hash = hash_password(payload.new_password)
    user.must_change_password = False
    token.used_at = now
    write_audit(db, organization_id=user.organization_id, actor=user, action="auth.password_reset.completed", target_type="user", target_id=str(user.id), request=request)
    db.commit()
    return MessageResponse(message="Password reset successfully")
