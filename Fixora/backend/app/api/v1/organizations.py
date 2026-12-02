from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.api.deps import OFFICER_ROLES, get_current_user, get_optional_user, require_officer_or_admin
from app.database.session import get_db
from app.models.aishe import AISHECollege, AISHEUniversity
from app.models.models import (
    FacultyProfile,
    IndustryCapability,
    Laboratory,
    Organization,
    UniversityDepartment,
    User,
)
from app.schemas.civic import (
    DepartmentCreate,
    DepartmentOut,
    FacultyCreate,
    FacultyOut,
    IndustryCapabilityOut,
    IndustryCapabilityUpsert,
    LaboratoryCreate,
    LaboratoryOut,
    OrganizationCreate,
    OrganizationFromAISHERequest,
    OrganizationOut,
    OrganizationPublicOut,
    OrganizationUpdate,
    OrganizationVerificationRequest,
)
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/organizations", tags=["Universities & Industry"])


def _org_query(db: Session):
    return db.query(Organization).options(
        joinedload(Organization.aishe_university),
        joinedload(Organization.aishe_college),
        joinedload(Organization.departments),
        joinedload(Organization.faculty_profiles),
        joinedload(Organization.laboratories),
        joinedload(Organization.industry_capability),
    )


def _load_org_or_404(db: Session, org_id: int) -> Organization:
    org = _org_query(db).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    return org


def _is_verified_status(val: str | None) -> bool:
    return (val or "").upper() == "VERIFIED"


def _serialize_org_for_viewer(org: Organization, viewer: Optional[User]) -> OrganizationOut | OrganizationPublicOut:
    if viewer is not None and viewer.role in OFFICER_ROLES:
        return OrganizationOut.model_validate(org)
    return OrganizationPublicOut.model_validate(org)


@router.get("", response_model=None)
def list_organizations(
    org_type: str | None = None,
    district: str | None = None,
    state: str | None = None,
    verified_status: str | None = None,
    aishe_linked: bool | None = Query(None),
    search: str | None = None,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
) -> list[Any]:
    q = _org_query(db)
    if org_type:
        q = q.filter(Organization.org_type == org_type)
    if district:
        q = q.filter(Organization.district.ilike(f"%{district.strip()}%"))
    if state:
        q = q.filter(Organization.state.ilike(f"%{state.strip()}%"))
    if verified_status:
        vs = verified_status.strip().upper()
        if vs == "VERIFIED":
            q = q.filter(Organization.verified_status.in_(["VERIFIED", "verified"]))
        elif vs == "PENDING_VERIFICATION":
            q = q.filter(Organization.verified_status.in_(["PENDING_VERIFICATION", "pending"]))
        else:
            q = q.filter(Organization.verified_status == vs)
    if aishe_linked is True:
        q = q.filter(
            (Organization.aishe_university_id.isnot(None)) | (Organization.aishe_college_id.isnot(None))
        )
    elif aishe_linked is False:
        q = q.filter(Organization.aishe_university_id.is_(None), Organization.aishe_college_id.is_(None))
    if search and search.strip():
        pat = f"%{search.strip()}%"
        q = q.filter(
            or_(
                Organization.name.ilike(pat),
                Organization.district.ilike(pat),
                Organization.state.ilike(pat),
            )
        )
    items = q.order_by(desc(Organization.created_at)).all()
    return [_serialize_org_for_viewer(o, current_user) for o in items]


@router.get("/{org_id}", response_model=None)
def get_organization(
    org_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
) -> Any:
    return _serialize_org_for_viewer(_load_org_or_404(db, org_id), current_user)


@router.post("/from-aishe/{aishe_id}", response_model=OrganizationOut, status_code=status.HTTP_201_CREATED)
def register_partner_from_aishe(
    aishe_id: str,
    payload: OrganizationFromAISHERequest,
    db: Session = Depends(get_db),
    officer: User = Depends(require_officer_or_admin),
) -> OrganizationOut:
    """Register an AISHE University as a Fixora Partner Organization (Admin only)."""
    if aishe_id.isdigit():
        aishe_uni = db.query(AISHEUniversity).filter(AISHEUniversity.id == int(aishe_id)).first()
    else:
        aishe_uni = db.query(AISHEUniversity).filter(AISHEUniversity.aishe_code == aishe_id.strip().upper()).first()
    if not aishe_uni:
        raise HTTPException(status_code=404, detail="AISHE university not found")

    existing = _org_query(db).filter(Organization.aishe_university_id == aishe_uni.id).first()
    if existing:
        if payload.idempotent:
            return OrganizationOut.model_validate(existing)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"AISHE university {aishe_uni.aishe_code} is already registered as Partner Organization #{existing.id}.",
        )

    address_val = payload.address
    if payload.city and payload.city.strip() and not address_val:
        address_val = payload.city.strip()

    org = Organization(
        name=(payload.name or aishe_uni.name).strip(),
        description=payload.description,
        org_type="university",
        verified_status=payload.initial_status,
        website=payload.website or aishe_uni.website,
        contact_email=payload.contact_email,
        contact_phone=payload.contact_phone,
        address=address_val,
        district=(payload.district or aishe_uni.district or "General").strip(),
        state=(payload.state or aishe_uni.state or "General").strip(),
        areas_of_expertise=payload.areas_of_expertise,
        available_resources=payload.available_resources,
        capacity_status=payload.capacity_status,
        max_active_projects=payload.max_active_projects,
        available_for_matching=payload.available_for_matching,
        aishe_university_id=aishe_uni.id,
        is_sample_data=False,
    )
    try:
        db.add(org)
        db.flush()

        for dept in payload.departments:
            db.add(
                UniversityDepartment(
                    organization_id=org.id,
                    source="organization_profile",
                    verification_status="PENDING",
                    **dept.model_dump(),
                )
            )
        for fac in payload.faculty_profiles:
            db.add(
                FacultyProfile(
                    organization_id=org.id,
                    user_id=officer.id,
                    source="organization_profile",
                    verification_status="PENDING",
                    **fac.model_dump(),
                )
            )
        for lab in payload.laboratories:
            db.add(
                Laboratory(
                    organization_id=org.id,
                    source="organization_profile",
                    verification_status="PENDING",
                    **lab.model_dump(),
                )
            )
        if payload.industry_capability is not None:
            db.add(IndustryCapability(organization_id=org.id, **payload.industry_capability.model_dump()))

        record_audit_event(
            db,
            actor_id=officer.id,
            actor_role=officer.role,
            action="ORGANIZATION_REGISTERED_FROM_AISHE",
            resource_type="Organization",
            resource_id=org.id,
            after_state={
                "aishe_code": aishe_uni.aishe_code,
                "aishe_university_id": aishe_uni.id,
                "verified_status": org.verified_status,
            },
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"AISHE university {aishe_uni.aishe_code} is already registered as a Partner Organization.",
        ) from exc

    return OrganizationOut.model_validate(_load_org_or_404(db, org.id))


@router.post("/from-aishe-college/{aishe_id}", response_model=OrganizationOut, status_code=status.HTTP_201_CREATED)
def register_partner_from_aishe_college(
    aishe_id: str,
    payload: OrganizationFromAISHERequest,
    db: Session = Depends(get_db),
    officer: User = Depends(require_officer_or_admin),
) -> OrganizationOut:
    """Register an AISHE College as a Fixora Partner Organization (Admin only)."""
    if aishe_id.isdigit():
        aishe_col = db.query(AISHECollege).filter(AISHECollege.id == int(aishe_id)).first()
    else:
        aishe_col = db.query(AISHECollege).filter(AISHECollege.aishe_code == aishe_id.strip().upper()).first()
    if not aishe_col:
        raise HTTPException(status_code=404, detail="AISHE college not found")

    existing = _org_query(db).filter(Organization.aishe_college_id == aishe_col.id).first()
    if existing:
        if payload.idempotent:
            return OrganizationOut.model_validate(existing)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"AISHE college {aishe_col.aishe_code} is already registered as Partner Organization #{existing.id}.",
        )

    address_val = payload.address
    if payload.city and payload.city.strip() and not address_val:
        address_val = payload.city.strip()

    org = Organization(
        name=(payload.name or aishe_col.name).strip(),
        description=payload.description,
        org_type="university",
        verified_status=payload.initial_status,
        website=payload.website or aishe_col.website,
        contact_email=payload.contact_email,
        contact_phone=payload.contact_phone,
        address=address_val,
        district=(payload.district or aishe_col.district or "General").strip(),
        state=(payload.state or aishe_col.state or "General").strip(),
        areas_of_expertise=payload.areas_of_expertise,
        available_resources=payload.available_resources,
        capacity_status=payload.capacity_status,
        max_active_projects=payload.max_active_projects,
        available_for_matching=payload.available_for_matching,
        aishe_college_id=aishe_col.id,
        is_sample_data=False,
    )
    try:
        db.add(org)
        db.flush()

        for dept in payload.departments:
            db.add(
                UniversityDepartment(
                    organization_id=org.id,
                    source="organization_profile",
                    verification_status="PENDING",
                    **dept.model_dump(),
                )
            )
        for fac in payload.faculty_profiles:
            db.add(
                FacultyProfile(
                    organization_id=org.id,
                    user_id=officer.id,
                    source="organization_profile",
                    verification_status="PENDING",
                    **fac.model_dump(),
                )
            )
        for lab in payload.laboratories:
            db.add(
                Laboratory(
                    organization_id=org.id,
                    source="organization_profile",
                    verification_status="PENDING",
                    **lab.model_dump(),
                )
            )
        if payload.industry_capability is not None:
            db.add(IndustryCapability(organization_id=org.id, **payload.industry_capability.model_dump()))

        record_audit_event(
            db,
            actor_id=officer.id,
            actor_role=officer.role,
            action="ORGANIZATION_REGISTERED_FROM_AISHE_COLLEGE",
            resource_type="Organization",
            resource_id=org.id,
            after_state={
                "aishe_code": aishe_col.aishe_code,
                "aishe_college_id": aishe_col.id,
                "verified_status": org.verified_status,
            },
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"AISHE college {aishe_col.aishe_code} is already registered as a Partner Organization.",
        ) from exc

    return OrganizationOut.model_validate(_load_org_or_404(db, org.id))


@router.post("", response_model=OrganizationOut, status_code=status.HTTP_201_CREATED)
def create_organization(
    payload: OrganizationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> OrganizationOut:
    aishe_uni: AISHEUniversity | None = None
    if payload.aishe_university_id is not None:
        aishe_uni = db.query(AISHEUniversity).filter(AISHEUniversity.id == payload.aishe_university_id).first()
        if not aishe_uni:
            raise HTTPException(status_code=404, detail="AISHE university not found")

    if payload.aishe_code and payload.aishe_code.strip():
        code = payload.aishe_code.strip().upper()
        by_code = db.query(AISHEUniversity).filter(AISHEUniversity.aishe_code == code).first()
        if not by_code:
            raise HTTPException(status_code=404, detail=f"AISHE university code '{code}' not found")
        if aishe_uni and aishe_uni.id != by_code.id:
            raise HTTPException(
                status_code=400,
                detail="aishe_university_id and aishe_code refer to different AISHE universities",
            )
        aishe_uni = by_code

    org_data = payload.model_dump(
        exclude={
            "city",
            "aishe_code",
            "departments",
            "faculty_profiles",
            "laboratories",
            "industry_capability",
        }
    )
    if aishe_uni:
        dup = db.query(Organization.id).filter(Organization.aishe_university_id == aishe_uni.id).first()
        if dup:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"AISHE university {aishe_uni.aishe_code} is already registered as Partner Organization #{dup[0]}.",
            )
        org_data["aishe_university_id"] = aishe_uni.id
        if (not org_data.get("state") or org_data["state"] == "General") and aishe_uni.state:
            org_data["state"] = aishe_uni.state
        if (not org_data.get("district") or org_data["district"] == "General") and aishe_uni.district:
            org_data["district"] = aishe_uni.district
        if not org_data.get("website") and aishe_uni.website:
            org_data["website"] = aishe_uni.website

    if payload.city and payload.city.strip() and not org_data.get("address"):
        org_data["address"] = payload.city.strip()

    org = Organization(
        **org_data,
        verified_status="verified" if current_user.role in OFFICER_ROLES else "pending",
    )
    try:
        db.add(org)
        db.flush()

        for dept in payload.departments:
            db.add(UniversityDepartment(organization_id=org.id, **dept.model_dump()))

        for fac in payload.faculty_profiles:
            db.add(FacultyProfile(organization_id=org.id, user_id=current_user.id, **fac.model_dump()))

        for lab in payload.laboratories:
            db.add(Laboratory(organization_id=org.id, **lab.model_dump()))

        if payload.industry_capability is not None:
            cap_data = payload.industry_capability.model_dump()
            if payload.city and payload.city.strip():
                details = dict(cap_data.get("details") or {})
                details.setdefault("city", payload.city.strip())
                cap_data["details"] = details
            db.add(IndustryCapability(organization_id=org.id, **cap_data))

        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Duplicate AISHE organization link.",
        ) from exc

    return OrganizationOut.model_validate(_load_org_or_404(db, org.id))


@router.patch("/{org_id}", response_model=OrganizationOut)
def update_organization(
    org_id: int,
    payload: OrganizationUpdate,
    db: Session = Depends(get_db),
    officer: User = Depends(require_officer_or_admin),
) -> OrganizationOut:
    org = _load_org_or_404(db, org_id)
    updates = payload.model_dump(exclude_unset=True, exclude={"trigger_re_review"})
    prev_state = {"verified_status": org.verified_status, "areas_of_expertise": org.areas_of_expertise}

    core_changed = (
        ("areas_of_expertise" in updates and updates["areas_of_expertise"] != org.areas_of_expertise)
        or ("available_resources" in updates and updates["available_resources"] != org.available_resources)
    )
    for k, v in updates.items():
        setattr(org, k, v)

    if _is_verified_status(org.verified_status) and (core_changed or payload.trigger_re_review):
        org.verified_status = "PENDING_VERIFICATION"
        org.verification_notes = (
            (org.verification_notes or "") + " [Re-review triggered after core profile update]"
        ).strip()

    record_audit_event(
        db,
        actor_id=officer.id,
        actor_role=officer.role,
        action="ORGANIZATION_UPDATED",
        resource_type="Organization",
        resource_id=org.id,
        before_state=prev_state,
        after_state={"verified_status": org.verified_status, **updates},
    )
    db.commit()
    return OrganizationOut.model_validate(_load_org_or_404(db, org.id))


@router.patch("/{org_id}/verification", response_model=OrganizationOut)
def update_organization_verification(
    org_id: int,
    payload: OrganizationVerificationRequest,
    db: Session = Depends(get_db),
    officer: User = Depends(require_officer_or_admin),
) -> OrganizationOut:
    org = _load_org_or_404(db, org_id)
    prev = org.verified_status
    org.verified_status = payload.status
    org.verified_by_id = officer.id
    org.verified_at = datetime.now(timezone.utc)
    if payload.verification_notes is not None:
        org.verification_notes = payload.verification_notes

    record_audit_event(
        db,
        actor_id=officer.id,
        actor_role=officer.role,
        action="ORGANIZATION_VERIFICATION_UPDATED",
        resource_type="Organization",
        resource_id=org.id,
        before_state={"verified_status": prev},
        after_state={"verified_status": payload.status},
        reason=payload.verification_notes,
    )
    db.commit()
    return OrganizationOut.model_validate(_load_org_or_404(db, org.id))


@router.get("/{org_id}/capabilities")
def get_organization_capabilities(org_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    org = _load_org_or_404(db, org_id)
    return {
        "organization_id": org.id,
        "areas_of_expertise": org.areas_of_expertise or [],
        "available_resources": org.available_resources or [],
        "departments": [DepartmentOut.model_validate(d) for d in org.departments],
        "faculty_profiles": [FacultyOut.model_validate(f) for f in org.faculty_profiles],
        "laboratories": [LaboratoryOut.model_validate(l) for l in org.laboratories],
        "industry_capability": (
            IndustryCapabilityOut.model_validate(org.industry_capability)
            if org.industry_capability
            else None
        ),
    }


@router.post("/{org_id}/verify", response_model=OrganizationOut)
def verify_organization(
    org_id: int,
    verified_status: str = "verified",
    db: Session = Depends(get_db),
    officer: User = Depends(require_officer_or_admin),
) -> OrganizationOut:
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    prev = org.verified_status
    org.verified_status = verified_status
    record_audit_event(
        db,
        actor_id=officer.id,
        actor_role=officer.role,
        action="ORGANIZATION_VERIFIED",
        resource_type="Organization",
        resource_id=org.id,
        before_state={"verified_status": prev},
        after_state={"verified_status": verified_status},
    )
    db.commit()
    db.refresh(org)
    return OrganizationOut.model_validate(org)


@router.post("/{org_id}/departments", response_model=DepartmentOut, status_code=status.HTTP_201_CREATED)
def add_department(
    org_id: int,
    payload: DepartmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_officer_or_admin),
) -> DepartmentOut:
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    dept = UniversityDepartment(organization_id=org.id, **payload.model_dump())
    db.add(dept)
    db.flush()
    record_audit_event(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="ORGANIZATION_DEPARTMENT_ADDED",
        resource_type="Organization",
        resource_id=org.id,
        after_state={"department": dept.name},
    )
    db.commit()
    db.refresh(dept)
    return DepartmentOut.model_validate(dept)


@router.delete("/{org_id}/departments/{dept_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_department(
    org_id: int,
    dept_id: int,
    db: Session = Depends(get_db),
    officer: User = Depends(require_officer_or_admin),
) -> None:
    dept = db.query(UniversityDepartment).filter(UniversityDepartment.id == dept_id, UniversityDepartment.organization_id == org_id).first()
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found")
    db.delete(dept)
    db.commit()


@router.post("/{org_id}/faculty", response_model=FacultyOut, status_code=status.HTTP_201_CREATED)
def add_faculty(
    org_id: int,
    payload: FacultyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_officer_or_admin),
) -> FacultyOut:
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    fac = FacultyProfile(organization_id=org.id, user_id=current_user.id, **payload.model_dump())
    db.add(fac)
    db.commit()
    db.refresh(fac)
    return FacultyOut.model_validate(fac)


@router.delete("/{org_id}/faculty/{faculty_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_faculty(
    org_id: int,
    faculty_id: int,
    db: Session = Depends(get_db),
    officer: User = Depends(require_officer_or_admin),
) -> None:
    fac = db.query(FacultyProfile).filter(FacultyProfile.id == faculty_id, FacultyProfile.organization_id == org_id).first()
    if not fac:
        raise HTTPException(status_code=404, detail="Faculty profile not found")
    db.delete(fac)
    db.commit()


@router.post("/{org_id}/laboratories", response_model=LaboratoryOut, status_code=status.HTTP_201_CREATED)
def add_laboratory(
    org_id: int,
    payload: LaboratoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_officer_or_admin),
) -> LaboratoryOut:
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    lab = Laboratory(organization_id=org.id, **payload.model_dump())
    db.add(lab)
    db.commit()
    db.refresh(lab)
    return LaboratoryOut.model_validate(lab)


@router.delete("/{org_id}/laboratories/{lab_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_laboratory(
    org_id: int,
    lab_id: int,
    db: Session = Depends(get_db),
    officer: User = Depends(require_officer_or_admin),
) -> None:
    lab = db.query(Laboratory).filter(Laboratory.id == lab_id, Laboratory.organization_id == org_id).first()
    if not lab:
        raise HTTPException(status_code=404, detail="Laboratory not found")
    db.delete(lab)
    db.commit()


@router.put("/{org_id}/industry-capability", response_model=IndustryCapabilityOut)
def upsert_industry_capability(
    org_id: int,
    payload: IndustryCapabilityUpsert,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_officer_or_admin),
) -> IndustryCapabilityOut:
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    if org.org_type == "university":
        raise HTTPException(
            status_code=422,
            detail="Industry capabilities apply to industry, startup, and CSR partners; use departments, faculty, and laboratories for universities.",
        )
    cap = db.query(IndustryCapability).filter(IndustryCapability.organization_id == org.id).first()
    prev_state = (
        {"domains": cap.domains, "tech_stack": cap.tech_stack}
        if cap
        else None
    )
    if cap:
        for k, v in payload.model_dump().items():
            setattr(cap, k, v)
    else:
        cap = IndustryCapability(organization_id=org.id, **payload.model_dump())
        db.add(cap)
    db.flush()
    record_audit_event(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="ORGANIZATION_INDUSTRY_CAPABILITY_UPDATED",
        resource_type="Organization",
        resource_id=org.id,
        before_state=prev_state,
        after_state={"domains": cap.domains, "tech_stack": cap.tech_stack},
    )
    db.commit()
    db.refresh(cap)
    return IndustryCapabilityOut.model_validate(cap)


@router.post("/seed-examples")
def seed_development_examples(
    db: Session = Depends(get_db),
    officer: User = Depends(require_officer_or_admin),
) -> dict[str, object]:
    """Seed clearly labeled development example universities and industry partners if none exist."""
    existing = db.query(Organization).filter(Organization.is_sample_data.is_(True)).count()
    if existing > 0:
        return {"message": "Development sample organizations already exist", "created": 0}

    univ1 = Organization(
        name="[Sample] Civic Tech Institute of Engineering",
        description="Development example university for civic infrastructure and water systems research.",
        org_type="university",
        verified_status="verified",
        district="Downtown",
        state="Sample State",
        latitude=42.3833,
        longitude=20.4333,
        areas_of_expertise=["Public Works", "Water Supply", "IoT Sensors", "Street Lighting"],
        is_sample_data=True,
    )
    db.add(univ1)
    db.flush()

    dept1 = UniversityDepartment(
        organization_id=univ1.id,
        name="Civil & Environmental Engineering",
        code="CEE",
        description="Smart urban infrastructure, water quality, and road maintenance",
    )
    db.add(dept1)
    db.flush()

    db.add(
        FacultyProfile(
            organization_id=univ1.id,
            department_id=dept1.id,
            name="[Sample] Dr. A. Sharma",
            designation="Associate Professor",
            expertise_areas=["Public Works", "Water Quality", "Road Infrastructure", "Street Lighting"],
            research_interests=["Smart City Sensors", "Civic Drainage"],
            publication_count=18,
            previous_deployment_count=3,
        )
    )
    db.add(
        Laboratory(
            organization_id=univ1.id,
            department_id=dept1.id,
            name="[Sample] Urban Infrastructure & IoT Lab",
            code="UIL-01",
            capabilities=["Water Testing", "IoT Prototyping", "Traffic Analytics"],
            equipment_list=["Smart Streetlight Controller", "Water Flow Sensors"],
        )
    )

    ind1 = Organization(
        name="[Sample] CivicGrid Solutions Partner",
        description="Development example industry partner providing mentorship and IoT deployment support.",
        org_type="industry_company",
        verified_status="verified",
        district="Downtown",
        state="Sample State",
        latitude=42.39,
        longitude=20.44,
        areas_of_expertise=["Public Works", "Environment", "Smart Sensors"],
        is_sample_data=True,
    )
    db.add(ind1)
    db.flush()
    db.add(
        IndustryCapability(
            organization_id=ind1.id,
            domains=["Public Works", "Environment", "Transportation"],
            tech_stack=["Python", "IoT", "LoRaWAN", "GIS"],
            mentorship_available=True,
            funding_available=True,
            equipment_available=True,
            api_access_available=True,
            deployment_support=True,
        )
    )

    db.commit()
    return {"message": "Development sample organizations seeded", "created": 2}

