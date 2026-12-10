from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.institution import Institution
from app.models.models import User
from app.schemas.institution import InstitutionListResponse, InstitutionOut

router = APIRouter(prefix="/institutions", tags=["Institutions"])


def _apply_filters(
    stmt,
    q: Optional[str] = None,
    state: Optional[str] = None,
    district: Optional[str] = None,
    institution_type: Optional[str] = None,
):
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Institution.name.ilike(pattern),
                Institution.aishe_code.ilike(pattern),
            )
        )
    if state:
        stmt = stmt.where(Institution.state.ilike(state.strip()))
    if district:
        stmt = stmt.where(Institution.district.ilike(district.strip()))
    if institution_type:
        stmt = stmt.where(Institution.institution_type.ilike(institution_type.strip()))
    return stmt


@router.get("", response_model=InstitutionListResponse)
def list_institutions(
    q: Optional[str] = Query(default=None, min_length=1, max_length=200),
    state: Optional[str] = Query(default=None, max_length=120),
    district: Optional[str] = Query(default=None, max_length=120),
    institution_type: Optional[str] = Query(default=None, max_length=120),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    base_stmt = _apply_filters(select(Institution), q, state, district, institution_type)
    total = db.execute(select(func.count()).select_from(base_stmt.subquery())).scalar_one()
    items = db.execute(
        base_stmt.order_by(Institution.name.asc()).offset(skip).limit(limit)
    ).scalars().all()
    return InstitutionListResponse(items=items, total=total, skip=skip, limit=limit)


@router.get("/search", response_model=list[InstitutionOut])
def search_institutions(
    q: str = Query(..., min_length=1, max_length=200),
    state: Optional[str] = Query(default=None, max_length=120),
    district: Optional[str] = Query(default=None, max_length=120),
    institution_type: Optional[str] = Query(default=None, max_length=120),
    limit: int = Query(default=15, ge=1, le=50),
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    stmt = _apply_filters(select(Institution), q, state, district, institution_type)
    return db.execute(stmt.order_by(Institution.name.asc()).limit(limit)).scalars().all()


@router.get("/{institution_id}", response_model=InstitutionOut)
def get_institution(
    institution_id: int,
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    inst = db.get(Institution, institution_id)
    if inst is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Institution not found")
    return inst
