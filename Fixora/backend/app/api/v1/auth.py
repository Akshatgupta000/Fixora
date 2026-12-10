from collections import defaultdict
from datetime import datetime, timezone
import math
import time
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from app.api.deps import AUTH_COOKIE_NAME, get_current_user, require_admin
from app.core.config import get_settings
from app.core.security import create_access_token, hash_password, verify_password
from app.database.session import get_db
from app.models.models import AuditEvent, User
from app.schemas.auth import (
    AccountDelete,
    AuditEventOut,
    PaginatedUsersOut,
    PasswordUpdate,
    ProfileUpdate,
    TokenResponse,
    UserLogin,
    UserOut,
    UserRegister,
    UserRoleUpdate,
    UserStatusUpdate,
)
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/auth", tags=["Authentication"])

_RATE_LIMIT_WINDOW_SECONDS = 60
_RATE_LIMIT_MAX_ATTEMPTS = 20
_rate_limit_buckets: dict[str, list[float]] = defaultdict(list)


def _check_rate_limit(request: Request, action: str) -> None:
    client_ip = request.client.host if request.client else "unknown"
    key = f"{action}:{client_ip}"
    now = time.monotonic()
    bucket = [t for t in _rate_limit_buckets[key] if now - t < _RATE_LIMIT_WINDOW_SECONDS]
    if len(bucket) >= _RATE_LIMIT_MAX_ATTEMPTS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many authentication attempts. Please try again in a minute.",
        )
    bucket.append(now)
    _rate_limit_buckets[key] = bucket


def _set_auth_cookie(response: Response, token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=AUTH_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=settings.APP_ENV == "production",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )


def _clear_auth_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=AUTH_COOKIE_NAME,
        httponly=True,
        samesite="lax",
        secure=settings.APP_ENV == "production",
        path="/",
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: UserRegister,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> TokenResponse:
    _check_rate_limit(request, "register")
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Email already registered")

    user = User(
        name=payload.name,
        email=payload.email,
        password=hash_password(payload.password),
        role="citizen",
        is_active=True,
        email_verified_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, {"role": user.role, "email": user.email})
    _set_auth_cookie(response, token)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenResponse)
def login(
    payload: UserLogin,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Standard login endpoint returning JWT token and setting HttpOnly cookie."""
    _check_rate_limit(request, "login")
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="The provided credentials are incorrect.",
        )
    if not getattr(user, "is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is inactive.",
        )
    if payload.expected_role and user.role != payload.expected_role:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"This account is not authorized for {payload.expected_role.title()} Login.",
        )
    token = create_access_token(user.id, {"role": user.role, "email": user.email})
    _set_auth_cookie(response, token)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/token", response_model=TokenResponse)
def token_endpoint(
    payload: UserLogin,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Alias for login to support legacy /token path."""
    return login(payload, request, response, db)


@router.post("/logout")
def logout(response: Response) -> dict[str, str]:
    _clear_auth_cookie(response)
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(current_user)


@router.patch("/profile", response_model=UserOut)
def update_profile(
    payload: ProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserOut:
    if payload.email != current_user.email:
        conflict = db.query(User).filter(User.email == payload.email, User.id != current_user.id).first()
        if conflict:
            raise HTTPException(status_code=422, detail="Email already in use")
        current_user.email_verified_at = None

    current_user.name = payload.name
    current_user.email = payload.email
    db.commit()
    db.refresh(current_user)
    return UserOut.model_validate(current_user)


@router.put("/password")
def update_password(
    payload: PasswordUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    if not verify_password(payload.current_password, current_user.password):
        raise HTTPException(status_code=422, detail="Current password is incorrect")
    current_user.password = hash_password(payload.password)
    db.commit()
    return {"message": "Password updated successfully"}


@router.delete("/profile")
def delete_account(
    payload: AccountDelete,
    response: Response,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    if not verify_password(payload.password, current_user.password):
        raise HTTPException(status_code=422, detail="Password is incorrect")
    db.delete(current_user)
    db.commit()
    _clear_auth_cookie(response)
    return {"message": "Account deleted successfully"}


# ---------------------------------------------------------------------------
# Admin User Management & Audit Logs (Admin-only)
# ---------------------------------------------------------------------------


@router.get("/users", response_model=PaginatedUsersOut)
def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None, max_length=120),
    role: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> PaginatedUsersOut:
    q = db.query(User)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        q = q.filter(User.name.ilike(pattern) | User.email.ilike(pattern))
    if role and role.strip():
        q = q.filter(User.role == role.strip().lower())
    if is_active is not None:
        q = q.filter(User.is_active.is_(is_active))

    total = q.with_entities(func.count(User.id)).scalar() or 0
    items = (
        q.order_by(desc(User.created_at), User.id.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return PaginatedUsersOut(
        items=[UserOut.model_validate(u) for u in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if total else 0,
    )


@router.get("/users/{user_id}", response_model=UserOut)
def get_user_detail(
    user_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> UserOut:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return UserOut.model_validate(user)


@router.patch("/users/{user_id}/role", response_model=UserOut)
def update_user_role(
    user_id: int,
    payload: UserRoleUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> UserOut:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == admin.id and payload.role != "admin":
        raise HTTPException(
            status_code=400,
            detail="Cannot change your own role to avoid admin self-lockout.",
        )
    if payload.role == "admin" or user.role == "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator accounts can only be provisioned or modified by the project owner.",
        )

    return UserOut.model_validate(user)


@router.patch("/users/{user_id}/status", response_model=UserOut)
def update_user_status(
    user_id: int,
    payload: UserStatusUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> UserOut:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == admin.id and not payload.is_active:
        raise HTTPException(
            status_code=400,
            detail="Cannot deactivate your own active admin account.",
        )
    if user.role == "admin" and user.id != admin.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator account status can only be modified by the project owner.",
        )

    prev_active = bool(user.is_active)
    if prev_active != payload.is_active:
        user.is_active = payload.is_active
        record_audit_event(
            db,
            actor_id=admin.id,
            actor_role=admin.role,
            action="USER_STATUS_UPDATED",
            resource_type="User",
            resource_id=user.id,
            before_state={"is_active": prev_active},
            after_state={"is_active": payload.is_active},
            reason=payload.reason,
        )
        db.commit()
        db.refresh(user)
    return UserOut.model_validate(user)


@router.get("/audit-logs", response_model=list[AuditEventOut])
def list_audit_logs(
    limit: int = Query(50, ge=1, le=200),
    resource_type: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> list[AuditEventOut]:
    q = db.query(AuditEvent)
    if resource_type and resource_type.strip():
        q = q.filter(AuditEvent.resource_type == resource_type.strip())
    events = q.order_by(desc(AuditEvent.created_at), desc(AuditEvent.id)).limit(limit).all()
    return [AuditEventOut.model_validate(e) for e in events]

