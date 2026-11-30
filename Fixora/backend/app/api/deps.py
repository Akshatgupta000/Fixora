from typing import Callable, Optional

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import decode_access_token
from app.database.session import get_db
from app.models.models import User

bearer_scheme = HTTPBearer(auto_error=False)

AUTH_COOKIE_NAME = "fixora_access_token"
# Current phase supports only Admin and Citizen; future roles (e.g. government_officer) can be added here.
OFFICER_ROLES = {"admin"}


def get_optional_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    token: Optional[str] = None
    if credentials and credentials.credentials:
        token = credentials.credentials
    else:
        token = request.cookies.get(AUTH_COOKIE_NAME)

    if not token:
        return None
    payload = decode_access_token(token)
    if not payload or "sub" not in payload:
        return None
    try:
        user_id = int(payload["sub"])
    except (ValueError, TypeError):
        return None
    user = db.query(User).filter(User.id == user_id).first()
    if not user or not getattr(user, "is_active", True):
        return None
    return user


def get_current_user(
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> User:
    if user:
        return user
    if get_settings().AUTH_DISABLED:
        fallback = (
            db.query(User).filter(User.role == "admin").order_by(User.id.asc()).first()
            or db.query(User).order_by(User.id.asc()).first()
        )
        if fallback:
            return fallback
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required",
        )
    return current_user


def require_citizen(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "citizen":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Citizen privileges required",
        )
    return current_user


def require_officer_or_admin(current_user: User = Depends(get_current_user)) -> User:
    """Enforce administrative access (currently Admin-only; extensible for future officer roles)."""
    if current_user.role not in OFFICER_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required",
        )
    return current_user


def require_roles(*allowed_roles: str) -> Callable[[User], User]:
    allowed = set(allowed_roles)

    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Required role: {', '.join(sorted(allowed))}",
            )
        return current_user

    return _checker
