from collections.abc import Callable
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from app.core.permissions import has_permission
from app.core.security import decode_token
from app.db import get_db
from app.models import User

bearer_scheme = HTTPBearer(auto_error=False)

def get_current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme), db: Session = Depends(get_db)) -> User:
    token = credentials.credentials if credentials else ""
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_token(token, "access")
        user_id = int(payload["sub"])
        organization_id = int(payload["org"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise credentials_error
    user = db.query(User).filter(User.id == user_id, User.organization_id == organization_id).one_or_none()
    if user is None or not user.is_active:
        raise credentials_error
    return user

def require_permission(permission: str) -> Callable:
    def dependency(user: User = Depends(get_current_user)) -> User:
        if not has_permission(user.role, user.custom_permissions, permission):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Permission required: {permission}")
        return user
    return dependency
