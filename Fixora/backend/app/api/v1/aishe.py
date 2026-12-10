"""AISHE University & College Directory API — read-only public endpoints plus
officer/admin-only import-management endpoints.

All database-write operations are delegated to the CLI import script
(app.scripts.import_aishe); this router is strictly read-only.
"""

import math
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_officer_or_admin
from app.database.session import get_db
from app.models.aishe import (
    AISHECollege,
    AISHEUniversity,
    DataImportBatch,
    DataQualityIssue,
)
from app.models.models import Organization
from app.schemas.aishe import (
    AISHECollegeOut,
    AISHEStats,
    AISHEUniversityOut,
    DataQualityIssueOut,
    PaginatedColleges,
    PaginatedImportBatches,
    PaginatedQualityIssues,
    PaginatedUniversities,
    DataImportBatchOut,
    AISHEUniversityListItem,
    AISHECollegeListItem,
)

router = APIRouter(prefix="/aishe", tags=["AISHE Directory"])


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------


def _paginate(query, order_col, page: int, page_size: int, session: Session):
    """Return (items, total) for a given SQLAlchemy select query without sorting inside COUNT(*)."""
    total = session.execute(select(func.count()).select_from(query.subquery())).scalar_one()
    items = (
        session.execute(query.order_by(order_col).offset((page - 1) * page_size).limit(page_size))
        .scalars()
        .all()
    )
    return items, total


# ---------------------------------------------------------------------------
# Public endpoints
# ---------------------------------------------------------------------------


@router.get("/stats", response_model=AISHEStats, summary="AISHE directory aggregate stats")
def get_aishe_stats(db: Session = Depends(get_db)):
    """Return high-level counts for the AISHE directory."""
    total_universities = db.execute(select(func.count(AISHEUniversity.id))).scalar_one()
    total_colleges = db.execute(select(func.count(AISHECollege.id))).scalar_one()

    states_covered = db.execute(
        select(func.count(AISHEUniversity.state.distinct())).where(
            AISHEUniversity.state.isnot(None)
        )
    ).scalar_one()

    unmatched_colleges = db.execute(
        select(func.count(AISHECollege.id)).where(
            AISHECollege.parent_relationship_status != "MATCHED"
        )
    ).scalar_one()

    last_batch = db.execute(
        select(DataImportBatch.completed_at)
        .where(DataImportBatch.import_status == "completed")
        .order_by(DataImportBatch.completed_at.desc())
        .limit(1)
    ).scalar_one_or_none()

    return AISHEStats(
        total_universities=total_universities,
        total_colleges=total_colleges,
        states_covered=states_covered,
        unmatched_colleges=unmatched_colleges,
        last_import=last_batch,
    )


@router.get(
    "/universities",
    response_model=PaginatedUniversities,
    summary="List AISHE universities (paginated)",
)
def list_universities(
    page: int = Query(1, ge=1, description="Page number (1-based)"),
    page_size: int = Query(20, ge=1, le=100, description="Results per page"),
    search: Optional[str] = Query(None, description="Name / AISHE code search"),
    state: Optional[str] = Query(None, description="Filter by state"),
    university_type: Optional[str] = Query(None, description="Filter by university type"),
    db: Session = Depends(get_db),
):
    """Return a paginated, filterable list of AISHE universities."""
    q = select(AISHEUniversity)

    if search:
        pattern = f"%{search}%"
        q = q.where(
            AISHEUniversity.name.ilike(pattern) | AISHEUniversity.aishe_code.ilike(pattern)
        )
    if state:
        q = q.where(AISHEUniversity.state.ilike(f"%{state}%"))
    if university_type:
        q = q.where(AISHEUniversity.university_type.ilike(f"%{university_type}%"))

    items, total = _paginate(q, AISHEUniversity.name, page, page_size, db)

    uni_ids = [u.id for u in items]
    reg_map: dict[int, tuple[int, str]] = {}
    if uni_ids:
        rows = (
            db.query(Organization.aishe_university_id, Organization.id, Organization.verified_status)
            .filter(Organization.aishe_university_id.in_(uni_ids))
            .all()
        )
        for aishe_uid, org_id, v_status in rows:
            if aishe_uid is not None:
                reg_map[aishe_uid] = (org_id, v_status)

    out_items = []
    for u in items:
        item = AISHEUniversityListItem.model_validate(u)
        if u.id in reg_map:
            item.registered_organization_id, item.registered_verification_status = reg_map[u.id]
        out_items.append(item)

    return PaginatedUniversities(
        items=out_items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if total else 0,
    )


@router.get(
    "/universities/{aishe_code}",
    response_model=AISHEUniversityOut,
    summary="Get a single AISHE university by AISHE code or numeric ID",
)
def get_university(aishe_code: str, db: Session = Depends(get_db)):
    """Return full details for a single university."""
    if aishe_code.isdigit():
        uni = db.execute(
            select(AISHEUniversity).where(AISHEUniversity.id == int(aishe_code))
        ).scalar_one_or_none()
    else:
        uni = db.execute(
            select(AISHEUniversity).where(AISHEUniversity.aishe_code == aishe_code.upper())
        ).scalar_one_or_none()
    if not uni:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="University not found")
    out = AISHEUniversityOut.model_validate(uni)
    reg = (
        db.query(Organization.id, Organization.verified_status)
        .filter(Organization.aishe_university_id == uni.id)
        .first()
    )
    if reg:
        out.registered_organization_id = reg[0]
        out.registered_verification_status = reg[1]
    return out


@router.get(
    "/colleges",
    response_model=PaginatedColleges,
    summary="List AISHE colleges (paginated)",
)
def list_colleges(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None),
    state: Optional[str] = Query(None),
    district: Optional[str] = Query(None),
    parent_relationship_status: Optional[str] = Query(None),
    parent_university_id: Optional[int] = Query(None, description="Filter by resolved parent university ID"),
    parent_university_code: Optional[str] = Query(None, description="Filter by reported parent university AISHE code"),
    management: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """Return a paginated, filterable list of AISHE colleges."""
    q = select(AISHECollege)

    if search:
        pattern = f"%{search}%"
        q = q.where(
            AISHECollege.name.ilike(pattern) | AISHECollege.aishe_code.ilike(pattern)
        )
    if state:
        q = q.where(AISHECollege.state.ilike(f"%{state}%"))
    if district:
        q = q.where(AISHECollege.district.ilike(f"%{district}%"))
    if parent_relationship_status:
        q = q.where(AISHECollege.parent_relationship_status == parent_relationship_status.upper())
    if parent_university_id is not None:
        q = q.where(AISHECollege.parent_university_id == parent_university_id)
    if parent_university_code:
        q = q.where(AISHECollege.reported_university_code == parent_university_code.upper())
    if management:
        q = q.where(AISHECollege.management.ilike(f"%{management}%"))

    items, total = _paginate(q, AISHECollege.name, page, page_size, db)

    col_ids = [c.id for c in items]
    reg_map: dict[int, tuple[int, str]] = {}
    if col_ids:
        rows = (
            db.query(Organization.aishe_college_id, Organization.id, Organization.verified_status)
            .filter(Organization.aishe_college_id.in_(col_ids))
            .all()
        )
        for aishe_cid, org_id, v_status in rows:
            if aishe_cid is not None:
                reg_map[aishe_cid] = (org_id, v_status)

    out_items = []
    for c in items:
        item = AISHECollegeListItem.model_validate(c)
        if c.id in reg_map:
            item.registered_organization_id, item.registered_verification_status = reg_map[c.id]
        out_items.append(item)

    return PaginatedColleges(
        items=out_items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if total else 0,
    )


@router.get(
    "/colleges/{aishe_code}",
    response_model=AISHECollegeOut,
    summary="Get a single AISHE college by AISHE code or numeric ID",
)
def get_college(aishe_code: str, db: Session = Depends(get_db)):
    """Return full details for a single college."""
    if aishe_code.isdigit():
        college = db.execute(
            select(AISHECollege).where(AISHECollege.id == int(aishe_code))
        ).scalar_one_or_none()
    else:
        college = db.execute(
            select(AISHECollege).where(AISHECollege.aishe_code == aishe_code.upper())
        ).scalar_one_or_none()
    if not college:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="College not found")
    out = AISHECollegeOut.model_validate(college)
    reg = (
        db.query(Organization.id, Organization.verified_status)
        .filter(Organization.aishe_college_id == college.id)
        .first()
    )
    if reg:
        out.registered_organization_id = reg[0]
        out.registered_verification_status = reg[1]
    return out


# ---------------------------------------------------------------------------
# Officer / Admin endpoints
# ---------------------------------------------------------------------------


@router.get(
    "/import/batches",
    response_model=PaginatedImportBatches,
    summary="List data import batches (officer/admin only)",
)
def list_import_batches(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    dataset_name: Optional[str] = Query(None),
    import_status: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _current_user=Depends(require_officer_or_admin),
):
    """Return a paginated list of AISHE import batch records."""
    q = select(DataImportBatch)
    if dataset_name:
        q = q.where(DataImportBatch.dataset_name.ilike(f"%{dataset_name}%"))
    if import_status:
        q = q.where(DataImportBatch.import_status == import_status.lower())
    items, total = _paginate(q, DataImportBatch.created_at.desc(), page, page_size, db)

    return PaginatedImportBatches(
        items=[DataImportBatchOut.model_validate(b) for b in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if total else 0,
    )


@router.get(
    "/import/quality-issues",
    response_model=PaginatedQualityIssues,
    summary="List data quality issues (officer/admin only)",
)
def list_quality_issues(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    resolution_status: Optional[str] = Query(None),
    dataset_type: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    import_batch_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    _current_user=Depends(require_officer_or_admin),
):
    """Return a paginated list of data quality issues."""
    q = select(DataQualityIssue)
    if resolution_status:
        q = q.where(DataQualityIssue.resolution_status == resolution_status.lower())
    if dataset_type:
        q = q.where(DataQualityIssue.dataset_type.ilike(f"%{dataset_type}%"))
    if severity:
        q = q.where(DataQualityIssue.severity == severity.lower())
    if import_batch_id:
        q = q.where(DataQualityIssue.import_batch_id == import_batch_id)
    items, total = _paginate(q, DataQualityIssue.created_at.desc(), page, page_size, db)

    return PaginatedQualityIssues(
        items=[DataQualityIssueOut.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if total else 0,
    )
