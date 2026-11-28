from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.database.session import get_db
from app.models.models import User
from app.schemas.auth import (
    AccountDelete,
    PasswordUpdate,
    ProfileUpdate,
    TokenResponse,
    UserLogin,
    UserOut,
    UserRegister,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: Session = Depends(get_db)) -> TokenResponse:
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Email already registered")

    user = User(
        name=payload.name,
        email=payload.email,
        password=hash_password(payload.password),
        role="citizen",
        email_verified_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, {"role": user.role, "email": user.email})
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin, db: Session = Depends(get_db)) -> TokenResponse:
    """Standard login endpoint returning JWT token."""
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="The provided credentials are incorrect.",
        )
    token = create_access_token(user.id, {"role": user.role, "email": user.email})
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))

@router.post("/token", response_model=TokenResponse)
def token_endpoint(payload: UserLogin, db: Session = Depends(get_db)) -> TokenResponse:
    """Alias for login to support legacy /token path."""
    return login(payload, db)


@router.post("/logout")
def logout(current_user: User = Depends(get_current_user)) -> dict[str, str]:
    # Stateless JWT logout; client discards token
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
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    if not verify_password(payload.password, current_user.password):
        raise HTTPException(status_code=422, detail="Password is incorrect")
    db.delete(current_user)
    db.commit()
    return {"message": "Account deleted successfully"}

