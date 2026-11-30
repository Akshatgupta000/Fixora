from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, require_officer_or_admin
from app.database.session import get_db
from app.models.aishe import AISHEUniversity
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
    OrganizationOut,
)
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/organizations", tags=["Universities & Industry"])


@router.get("", response_model=list[OrganizationOut])
def list_organizations(
    org_type: str | None = None,
    district: str | None = None,
    db: Session = Depends(get_db),
) -> list[OrganizationOut]:
    q = db.query(Organization).options(
        joinedload(Organization.aishe_university),
        joinedload(Organization.departments),
        joinedload(Organization.faculty_profiles),
        joinedload(Organization.laboratories),
        joinedload(Organization.industry_capability),
    )
    if org_type:
        q = q.filter(Organization.org_type == org_type)
    if district:
        q = q.filter(Organization.district == district)
    items = q.order_by(desc(Organization.created_at)).all()
    return [OrganizationOut.model_validate(o) for o in items]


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
        verified_status="verified" if current_user.role in {"admin", "government_officer"} else "pending",
    )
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
    created = (
        db.query(Organization)
        .options(
            joinedload(Organization.aishe_university),
            joinedload(Organization.departments),
            joinedload(Organization.faculty_profiles),
            joinedload(Organization.laboratories),
            joinedload(Organization.industry_capability),
        )
        .filter(Organization.id == org.id)
        .one()
    )
    return OrganizationOut.model_validate(created)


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
    current_user: User = Depends(get_current_user),
) -> DepartmentOut:
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    dept = UniversityDepartment(organization_id=org.id, **payload.model_dump())
    db.add(dept)
    db.commit()
    db.refresh(dept)
    return DepartmentOut.model_validate(dept)


@router.post("/{org_id}/faculty", response_model=FacultyOut, status_code=status.HTTP_201_CREATED)
def add_faculty(
    org_id: int,
    payload: FacultyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FacultyOut:
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    fac = FacultyProfile(organization_id=org.id, user_id=current_user.id, **payload.model_dump())
    db.add(fac)
    db.commit()
    db.refresh(fac)
    return FacultyOut.model_validate(fac)


@router.post("/{org_id}/laboratories", response_model=LaboratoryOut, status_code=status.HTTP_201_CREATED)
def add_laboratory(
    org_id: int,
    payload: LaboratoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> LaboratoryOut:
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    lab = Laboratory(organization_id=org.id, **payload.model_dump())
    db.add(lab)
    db.commit()
    db.refresh(lab)
    return LaboratoryOut.model_validate(lab)


@router.put("/{org_id}/industry-capability", response_model=IndustryCapabilityOut)
def upsert_industry_capability(
    org_id: int,
    payload: IndustryCapabilityUpsert,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> IndustryCapabilityOut:
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    cap = db.query(IndustryCapability).filter(IndustryCapability.organization_id == org.id).first()
    if cap:
        for k, v in payload.model_dump().items():
            setattr(cap, k, v)
    else:
        cap = IndustryCapability(organization_id=org.id, **payload.model_dump())
        db.add(cap)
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

