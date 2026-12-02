"""Explainable 8-dimension Smart Matching Engine & Capability Extractor for Fixora."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.models.aishe import AISHECollege, AISHEUniversity
from app.models.models import (
    Collaboration,
    Feedback,
    InnovationChallenge,
    Organization,
    ProblemCluster,
    SmartMatchRecommendation,
    User,
)
from app.services.matching_service import score_geographic_suitability

logger = logging.getLogger(__name__)

SMART_MATCH_VERSION = "smart-match-v2.0.0"

SMART_MATCH_WEIGHTS: dict[str, float] = {
    "DOMAIN_MATCH": 0.25,
    "CAPABILITY_MATCH": 0.20,
    "GEOGRAPHIC_PROXIMITY": 0.15,
    "RESOURCE_READINESS": 0.15,
    "SUPPORT_FIT": 0.10,
    "TRACK_RECORD": 0.05,
    "CAPACITY_FIT": 0.05,
    "CREDIBILITY": 0.05,
}

# Deterministic domain/capability keyword dictionary for reliable fallback
DOMAIN_CAPABILITY_RULES: list[dict[str, Any]] = [
    {
        "domain": "Water & Sanitation",
        "subdomain": "Water Quality & Distribution",
        "keywords": ("water", "pipeline", "leak", "drain", "sewage", "sanitation", "flood", "drinking", "borewell", "contamination"),
        "capabilities": ["IoT Water Sensors", "Hydrology", "Civil & Environmental Engineering", "Water Quality Testing", "GIS Mapping"],
        "org_types": ["university", "industry_company", "startup", "csr_org"],
    },
    {
        "domain": "Roads & Transport",
        "subdomain": "Urban Mobility & Infrastructure",
        "keywords": ("road", "pothole", "traffic", "transport", "bridge", "highway", "bus", "commute", "signal", "footpath"),
        "capabilities": ["Civil Engineering", "Computer Vision", "Smart Traffic Systems", "Structural Testing", "GIS & Fleet Analytics"],
        "org_types": ["university", "industry_company", "startup"],
    },
    {
        "domain": "Energy & Streetlights",
        "subdomain": "Clean Energy & Grid Reliability",
        "keywords": ("power", "electricity", "streetlight", "solar", "grid", "outage", "transformer", "energy", "lighting"),
        "capabilities": ["Electrical Engineering", "Solar Microgrids", "IoT Smart Lighting", "Power Electronics", "Energy Auditing"],
        "org_types": ["university", "industry_company", "startup", "csr_org"],
    },
    {
        "domain": "Waste & Environment",
        "subdomain": "Solid Waste & Air Quality",
        "keywords": ("waste", "garbage", "trash", "pollution", "air", "smoke", "compost", "recycle", "plastic", "landfill"),
        "capabilities": ["Environmental Engineering", "Waste-to-Energy", "Air Quality Monitoring", "Route Optimization", "Biotechnology"],
        "org_types": ["university", "startup", "csr_org", "industry_company"],
    },
    {
        "domain": "Public Health",
        "subdomain": "Community Healthcare & Diagnostics",
        "keywords": ("health", "hospital", "clinic", "disease", "dengue", "malaria", "medicine", "ambulance", "nutrition"),
        "capabilities": ["Public Health", "Biomedical Engineering", "Epidemiology", "Telemedicine", "Mobile Diagnostics"],
        "org_types": ["university", "csr_org", "startup", "industry_company"],
    },
    {
        "domain": "Agriculture & Rural",
        "subdomain": "Precision Agriculture & Supply Chain",
        "keywords": ("farm", "crop", "soil", "irrigation", "agri", "livestock", "harvest", "mandi", "pesticide"),
        "capabilities": ["Agronomy", "Soil Sensors", "Drone Imaging", "Supply Chain Tech", "Biotechnology"],
        "org_types": ["university", "startup", "csr_org"],
    },
    {
        "domain": "Digital Governance & Safety",
        "subdomain": "Civic Tech & Public Safety",
        "keywords": ("safety", "crime", "cctv", "cyber", "portal", "grievance", "school", "education", "digital", "wifi"),
        "capabilities": ["AI/ML", "Cloud & Web Platforms", "Cybersecurity", "EdTech", "Data Analytics"],
        "org_types": ["university", "industry_company", "startup"],
    },
]

DOMAIN_DEPARTMENT_SYNONYMS: dict[str, tuple[str, ...]] = {
    "water": ("civil", "environmental", "water", "hydro", "chemical", "sanitation"),
    "road": ("civil", "transport", "urban", "structural", "mechanical"),
    "transport": ("civil", "transport", "urban", "computer", "electrical"),
    "energy": ("electrical", "electronics", "energy", "power", "renewable", "mechanical"),
    "waste": ("environmental", "chemical", "biotech", "civil", "sustainability"),
    "health": ("medical", "bio", "pharma", "health", "life sciences"),
    "agri": ("agri", "bio", "food", "botany", "rural"),
    "digital": ("computer", "information", "ai", "data", "software", "electronics"),
    "public": ("civil", "urban", "public", "computer", "environmental"),
}


def classify_match_category(total_score: float) -> str:
    if total_score >= 75.0:
        return "STRONG_MATCH"
    if total_score >= 55.0:
        return "MODERATE_MATCH"
    if total_score >= 40.0:
        return "SUPPORTING_MATCH"
    return "LOW_MATCH"


def classify_confidence_level(score_coverage: float) -> str:
    if score_coverage >= 0.80:
        return "HIGH"
    if score_coverage >= 0.50:
        return "MEDIUM"
    return "LOW"


def extract_challenge_capabilities(
    *,
    title: str,
    description: str,
    domain: Optional[str] = None,
    subdomain: Optional[str] = None,
    problem_statement: Optional[str] = None,
) -> dict[str, Any]:
    """Deterministically extract domain, subdomain, capabilities, org types, and complexity."""
    combined = f"{title} {description} {domain or ''} {subdomain or ''} {problem_statement or ''}".lower()

    best_rule: Optional[dict[str, Any]] = None
    best_hits = 0
    for rule in DOMAIN_CAPABILITY_RULES:
        hits = sum(1 for kw in rule["keywords"] if kw in combined)
        if hits > best_hits:
            best_hits = hits
            best_rule = rule

    resolved_domain = (domain or "").strip() or (best_rule["domain"] if best_rule else "Public Infrastructure")
    resolved_subdomain = (subdomain or "").strip() or (best_rule["subdomain"] if best_rule else "Civic Innovation")
    capabilities = list(best_rule["capabilities"]) if best_rule else [resolved_domain, "Field Pilot Execution", "Data Analytics"]
    suggested_org_types = list(best_rule["org_types"]) if best_rule else ["university", "industry_company", "startup"]

    word_count = len(combined.split())
    if any(k in combined for k in ("critical", "emergency", "city-wide", "district-wide", "multi-ward", "hazardous")):
        complexity = "high"
    elif word_count > 45:
        complexity = "medium"
    else:
        complexity = "medium"

    summary = (
        f"Civic challenge in {resolved_domain} ({resolved_subdomain}) requiring "
        f"{', '.join(capabilities[:3])} capabilities."
    )

    return {
        "domain": resolved_domain,
        "subdomain": resolved_subdomain,
        "required_capabilities": capabilities,
        "suggested_org_types": suggested_org_types,
        "complexity_level": complexity,
        "ai_summary": summary,
    }


def create_challenge_from_source(
    db: Session,
    *,
    actor: User,
    feedback_id: Optional[int] = None,
    cluster_id: Optional[int] = None,
    title_override: Optional[str] = None,
    priority_override: Optional[str] = None,
) -> InnovationChallenge:
    """Create and capability-enrich an InnovationChallenge from a Feedback or ProblemCluster."""
    import secrets
    import string

    if not feedback_id and not cluster_id:
        raise ValueError("Either feedback_id or cluster_id must be provided.")

    source_fb: Optional[Feedback] = None
    source_cluster: Optional[ProblemCluster] = None

    if feedback_id is not None:
        source_fb = db.query(Feedback).filter(Feedback.id == feedback_id).first()
        if not source_fb:
            raise LookupError("Source feedback not found")
    if cluster_id is not None:
        source_cluster = db.query(ProblemCluster).filter(ProblemCluster.id == cluster_id).first()
        if not source_cluster:
            raise LookupError("Source problem cluster not found")

    if source_cluster is not None:
        raw_title = title_override or source_cluster.name
        raw_desc = source_cluster.summary or f"Clustered civic challenge for {source_cluster.name}"
        raw_domain = source_cluster.domain
        district = source_cluster.district or "General"
        lat = None
        lon = None
        priority = priority_override or source_cluster.priority or "high"
        beneficiaries = max(100, source_cluster.deduplicated_population or source_cluster.raw_total_population or 100)
    else:
        assert source_fb is not None
        raw_title = title_override or source_fb.title
        raw_desc = source_fb.description
        raw_domain = source_fb.category or "Public Infrastructure"
        district = source_fb.district or "General"
        lat = source_fb.latitude
        lon = source_fb.longitude
        priority = priority_override or (source_fb.urgency_level or "high")
        beneficiaries = 250

    extracted = extract_challenge_capabilities(
        title=raw_title,
        description=raw_desc,
        domain=raw_domain,
    )
    code = "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(6))

    challenge = InnovationChallenge(
        reference_number=f"CHG-{code}",
        title=raw_title[:255],
        description=raw_desc,
        problem_statement=raw_desc[:1000],
        domain=extracted["domain"],
        subdomain=extracted["subdomain"],
        department=extracted["domain"],
        district=district,
        latitude=lat,
        longitude=lon,
        priority=priority if priority in ("low", "medium", "high", "critical") else "high",
        source_feedback_id=source_fb.id if source_fb else None,
        cluster_id=source_cluster.id if source_cluster else None,
        created_by_id=actor.id,
        status="open",
        required_expertise=extracted["required_capabilities"],
        required_capabilities=extracted["required_capabilities"],
        suggested_org_types=extracted["suggested_org_types"],
        complexity_level=extracted["complexity_level"],
        ai_summary=extracted["ai_summary"],
        estimated_beneficiaries=beneficiaries,
    )
    db.add(challenge)
    db.commit()
    db.refresh(challenge)
    return challenge


def _is_active_capability(rec: Any) -> bool:
    if getattr(rec, "is_archived", False):
        return False
    vs = (getattr(rec, "verification_status", "") or "").upper()
    return vs != "REJECTED"


def _collect_org_tokens(org: Organization) -> tuple[list[str], list[str], list[str], dict[str, int]]:
    """Return (domain_tokens, capability_tokens, resource_tokens, verification_counts) for any Organization."""
    domain_tokens: list[str] = [*(org.areas_of_expertise or [])]
    cap_tokens: list[str] = [*(org.areas_of_expertise or [])]
    resource_tokens: list[str] = [*(org.available_resources or [])]
    ver_counts = {"verified": 0, "unverified": 0}

    for dept in org.departments:
        if not _is_active_capability(dept):
            continue
        ver_counts["verified" if (dept.verification_status or "").upper() == "VERIFIED" else "unverified"] += 1
        domain_tokens.append(dept.name)
        if dept.description:
            domain_tokens.append(dept.description)
    for fac in org.faculty_profiles:
        if not _is_active_capability(fac):
            continue
        ver_counts["verified" if (fac.verification_status or "").upper() == "VERIFIED" else "unverified"] += 1
        cap_tokens.extend(fac.expertise_areas or [])
        cap_tokens.extend(fac.research_interests or [])
    for lab in org.laboratories:
        if not _is_active_capability(lab):
            continue
        ver_counts["verified" if (lab.verification_status or "").upper() == "VERIFIED" else "unverified"] += 1
        resource_tokens.append(lab.name)
        resource_tokens.extend(lab.capabilities or [])
        resource_tokens.extend(lab.equipment_list or [])
        cap_tokens.extend(lab.capabilities or [])

    if org.industry_capability and _is_active_capability(org.industry_capability):
        ic = org.industry_capability
        ver_counts["verified" if (ic.verification_status or "").upper() == "VERIFIED" else "unverified"] += 1
        domain_tokens.extend(ic.domains or [])
        cap_tokens.extend(ic.domains or [])
        cap_tokens.extend(ic.tech_stack or [])
        if isinstance(ic.details, dict):
            svc = ic.details.get("services_capabilities")
            if isinstance(svc, str) and svc.strip():
                cap_tokens.append(svc.strip())
            sec = ic.details.get("industry_sector")
            if isinstance(sec, str) and sec.strip():
                domain_tokens.append(sec.strip())
            coll = ic.details.get("collaboration_interests")
            if isinstance(coll, list):
                resource_tokens.extend(str(x) for x in coll if x)
        if ic.mentorship_available:
            resource_tokens.append("Mentorship")
        if ic.funding_available:
            resource_tokens.append("Funding")
        if ic.api_access_available:
            resource_tokens.append("APIs & Cloud")
        if ic.equipment_available:
            resource_tokens.append("Equipment")
        if ic.deployment_support:
            resource_tokens.append("Field Deployment")

    return (
        [str(t).strip() for t in domain_tokens if t and str(t).strip()],
        [str(t).strip() for t in cap_tokens if t and str(t).strip()],
        [str(t).strip() for t in resource_tokens if t and str(t).strip()],
        ver_counts,
    )


def _compute_domain_score(challenge: InnovationChallenge, domain_tokens: list[str]) -> tuple[float, list[str]]:
    domain_lower = (challenge.domain or "").lower()
    sub_lower = (challenge.subdomain or "").lower()
    tokens_lower = [t.lower() for t in domain_tokens]
    evidence: list[str] = []

    if not tokens_lower:
        return 25.0, []

    exact_or_partial = 0
    for tok, raw in zip(tokens_lower, domain_tokens):
        if (domain_lower and (domain_lower in tok or tok in domain_lower)) or (
            sub_lower and (sub_lower in tok or tok in sub_lower)
        ):
            exact_or_partial += 1
            evidence.append(raw)
        else:
            for key, syns in DOMAIN_DEPARTMENT_SYNONYMS.items():
                if key in domain_lower and any(s in tok for s in syns):
                    exact_or_partial += 1
                    evidence.append(raw)
                    break

    unique_ev = list(dict.fromkeys(evidence))[:5]
    if exact_or_partial == 0:
        return 20.0, []
    return min(100.0, 55.0 + len(unique_ev) * 15.0), unique_ev


def _compute_capability_score(
    required_caps: list[str], cap_tokens: list[str]
) -> tuple[float, list[str], list[str]]:
    if not required_caps:
        return 60.0, [], []
    cap_lower = [c.lower() for c in cap_tokens]
    matched: list[str] = []
    missing: list[str] = []

    for req in required_caps:
        req_l = req.lower()
        req_words = [w for w in req_l.replace("&", " ").split() if len(w) > 2]
        if any(req_l in cl or cl in req_l or any(w in cl for w in req_words) for cl in cap_lower):
            matched.append(req)
        else:
            missing.append(req)

    score = round((len(matched) / len(required_caps)) * 100.0, 2)
    return min(100.0, score), matched, missing


def _compute_resource_and_support(
    org: Organization, resource_tokens: list[str], required_caps: list[str]
) -> tuple[float, float, list[str], list[str]]:
    res_evidence: list[str] = []
    sup_evidence: list[str] = []

    # Resource / Lab / Infrastructure readiness
    if org.org_type == "university":
        lab_count = len(org.laboratories)
        dept_count = len(org.departments)
        if lab_count > 0:
            res_score = min(100.0, 55.0 + lab_count * 20.0)
            res_evidence.extend([l.name for l in org.laboratories[:3]])
        elif dept_count > 0:
            res_score = 45.0
            res_evidence.append(f"{dept_count} academic departments")
        else:
            res_score = 20.0
    else:
        ic = org.industry_capability
        equip = 1 if (ic and ic.equipment_available) else 0
        apis = 1 if (ic and ic.api_access_available) else 0
        deploy = 1 if (ic and ic.deployment_support) else 0
        res_count = equip + apis + deploy + (1 if resource_tokens else 0)
        res_score = min(100.0, 30.0 + res_count * 20.0) if res_count > 0 else 25.0
        if ic:
            if ic.equipment_available:
                res_evidence.append("Equipment available")
            if ic.api_access_available:
                res_evidence.append("API / Cloud tools")
            if ic.deployment_support:
                res_evidence.append("Deployment infrastructure")

    # Funding / Mentorship / Pilot Support Fit
    if org.org_type == "university":
        fac_count = len(org.faculty_profiles)
        lab_count = len(org.laboratories)
        sup_score = min(100.0, 40.0 + fac_count * 15.0 + lab_count * 10.0) if (fac_count or lab_count) else 30.0
        if fac_count:
            sup_evidence.append(f"{fac_count} faculty mentors")
        if lab_count:
            sup_evidence.append("Research lab pilot support")
    else:
        ic = org.industry_capability
        flags = 0
        if ic:
            if ic.funding_available:
                flags += 1
                sup_evidence.append("CSR / Innovation funding")
            if ic.mentorship_available:
                flags += 1
                sup_evidence.append("Technical mentorship")
            if ic.deployment_support:
                flags += 1
                sup_evidence.append("Pilot & field deployment support")
        sup_score = min(100.0, 25.0 + flags * 25.0)

    return res_score, sup_score, res_evidence, sup_evidence


def _compute_track_record(db: Session, org: Organization) -> tuple[float, list[str]]:
    pubs = sum(f.publication_count or 0 for f in org.faculty_profiles)
    fac_deploys = sum(f.previous_deployment_count or 0 for f in org.faculty_profiles)
    completed_collabs = (
        db.query(func.count(Collaboration.id))
        .filter(Collaboration.industry_org_id == org.id, Collaboration.status == "COMPLETED")
        .scalar()
        or 0
    )
    score = min(100.0, 20.0 + min(40.0, pubs * 1.5) + min(40.0, (fac_deploys + completed_collabs) * 20.0))
    ev = []
    if pubs:
        ev.append(f"{pubs} publications")
    if fac_deploys:
        ev.append(f"{fac_deploys} prior deployments")
    if completed_collabs:
        ev.append(f"{completed_collabs} completed Fixora collaborations")
    return float(round(score, 2)), ev or ["New civic partner profile"]


def _compute_capacity_fit(db: Session, org: Organization) -> tuple[float, list[str]]:
    active_collabs = (
        db.query(func.count(Collaboration.id))
        .filter(
            Collaboration.industry_org_id == org.id,
            Collaboration.status.in_(["APPROVED", "ACCEPTED_BY_PARTNER", "IN_PROGRESS", "PILOT"]),
        )
        .scalar()
        or 0
    )
    max_proj = max(1, org.max_active_projects or 5)
    ratio = active_collabs / max_proj
    if org.capacity_status == "unavailable" or ratio >= 1.0:
        score = 15.0
    elif org.capacity_status == "at_capacity" or ratio >= 0.8:
        score = 40.0
    elif org.capacity_status == "limited" or ratio >= 0.5:
        score = 70.0
    else:
        score = 100.0
    return score, [f"Capacity: {org.capacity_status} ({active_collabs}/{max_proj} active)"]


def _compute_credibility(org: Organization) -> tuple[float, list[str]]:
    ev = []
    vs = (org.verified_status or "").upper()
    if vs == "VERIFIED":
        base = 90.0
        ev.append("Verified Fixora partner")
    elif vs in ("PENDING_VERIFICATION", "PENDING"):
        base = 45.0
        ev.append("Pending verification (capabilities unverified)")
    elif vs == "DRAFT":
        base = 30.0
        ev.append("Draft profile (unverified)")
    else:
        base = 15.0
        ev.append(f"Status: {org.verified_status}")

    if org.aishe_university_id or org.aishe_college_id:
        base = min(100.0, base + 10.0)
        ev.append("AISHE directory identity linked")
    return base, ev


def _recommend_collaboration_type(org: Organization, matched_caps: list[str]) -> str:
    if org.org_type == "university":
        if org.laboratories:
            return "PROTOTYPE" if matched_caps else "RESEARCH"
        return "RESEARCH"
    if org.org_type == "csr_org":
        return "FUNDING"
    ic = org.industry_capability
    if ic:
        if ic.deployment_support:
            return "DEPLOYMENT"
        if ic.funding_available:
            return "FUNDING"
        if ic.mentorship_available:
            return "MENTORSHIP"
    return "PILOT"


def run_smart_matching_for_challenge(
    db: Session,
    challenge: InnovationChallenge,
    *,
    org_types: Optional[list[str]] = None,
    district: Optional[str] = None,
    state: Optional[str] = None,
    verified_only: bool = False,
    aishe_linked_only: bool = False,
    min_score: float = 0.0,
) -> list[dict[str, Any]]:
    """Run deterministic 8-dimension explainable smart matching and persist results."""
    required_caps = list(challenge.required_capabilities or challenge.required_expertise or [])
    if not required_caps:
        extracted = extract_challenge_capabilities(
            title=challenge.title,
            description=challenge.description,
            domain=challenge.domain,
            subdomain=challenge.subdomain,
            problem_statement=challenge.problem_statement,
        )
        required_caps = extracted["required_capabilities"]

    q = (
        db.query(Organization)
        .options(
            joinedload(Organization.departments),
            joinedload(Organization.faculty_profiles),
            joinedload(Organization.laboratories),
            joinedload(Organization.industry_capability),
        )
        .filter(
            Organization.available_for_matching.is_(True),
            func.upper(Organization.verified_status).notin_(["REJECTED", "SUSPENDED"]),
        )
    )
    if org_types:
        q = q.filter(Organization.org_type.in_(org_types))
    if district:
        q = q.filter(func.lower(Organization.district) == district.strip().lower())
    if state:
        q = q.filter(func.lower(Organization.state) == state.strip().lower())
    if verified_only:
        q = q.filter(func.upper(Organization.verified_status) == "VERIFIED")
    if aishe_linked_only:
        q = q.filter(
            (Organization.aishe_university_id.isnot(None)) | (Organization.aishe_college_id.isnot(None))
        )

    orgs = q.all()

    # Preserve existing admin review decisions if re-running matching
    existing_reviews: dict[int, dict[str, Any]] = {}
    for rec in (
        db.query(SmartMatchRecommendation)
        .filter(SmartMatchRecommendation.challenge_id == challenge.id)
        .all()
    ):
        existing_reviews[rec.organization_id] = {
            "admin_status": rec.admin_status,
            "reviewed_by_id": rec.reviewed_by_id,
            "reviewed_at": rec.reviewed_at,
            "review_notes": rec.review_notes,
        }

    scored: list[dict[str, Any]] = []
    for org in orgs:
        domain_tokens, cap_tokens, resource_tokens, ver_counts = _collect_org_tokens(org)

        domain_score, domain_ev = _compute_domain_score(challenge, domain_tokens)
        cap_score, matched_caps, missing_caps = _compute_capability_score(required_caps, cap_tokens)
        geo_score = score_geographic_suitability(
            challenge.latitude,
            challenge.longitude,
            challenge.district,
            org.latitude,
            org.longitude,
            org.district,
        )
        res_score, sup_score, res_ev, sup_ev = _compute_resource_and_support(org, resource_tokens, required_caps)
        track_score, track_ev = _compute_track_record(db, org)
        capacity_score, capacity_ev = _compute_capacity_fit(db, org)
        cred_score, cred_ev = _compute_credibility(org)

        breakdown = [
            {
                "dimension": "domain_match",
                "label": "Domain & Subdomain Match",
                "weight": SMART_MATCH_WEIGHTS["DOMAIN_MATCH"],
                "raw_score": round(domain_score, 2),
                "weighted_contribution": round(domain_score * SMART_MATCH_WEIGHTS["DOMAIN_MATCH"], 2),
                "evidence": domain_ev,
            },
            {
                "dimension": "capability_match",
                "label": "Technical / Research Capability",
                "weight": SMART_MATCH_WEIGHTS["CAPABILITY_MATCH"],
                "raw_score": round(cap_score, 2),
                "weighted_contribution": round(cap_score * SMART_MATCH_WEIGHTS["CAPABILITY_MATCH"], 2),
                "evidence": matched_caps,
            },
            {
                "dimension": "geographic_proximity",
                "label": "Geographic Proximity",
                "weight": SMART_MATCH_WEIGHTS["GEOGRAPHIC_PROXIMITY"],
                "raw_score": round(geo_score, 2),
                "weighted_contribution": round(geo_score * SMART_MATCH_WEIGHTS["GEOGRAPHIC_PROXIMITY"], 2),
                "evidence": [f"{org.district}, {org.state}"],
            },
            {
                "dimension": "resource_readiness",
                "label": "Resource / Lab / Infrastructure",
                "weight": SMART_MATCH_WEIGHTS["RESOURCE_READINESS"],
                "raw_score": round(res_score, 2),
                "weighted_contribution": round(res_score * SMART_MATCH_WEIGHTS["RESOURCE_READINESS"], 2),
                "evidence": res_ev,
            },
            {
                "dimension": "support_fit",
                "label": "Funding / Mentorship / Pilot Support",
                "weight": SMART_MATCH_WEIGHTS["SUPPORT_FIT"],
                "raw_score": round(sup_score, 2),
                "weighted_contribution": round(sup_score * SMART_MATCH_WEIGHTS["SUPPORT_FIT"], 2),
                "evidence": sup_ev,
            },
            {
                "dimension": "track_record",
                "label": "Past Civic Impact & Track Record",
                "weight": SMART_MATCH_WEIGHTS["TRACK_RECORD"],
                "raw_score": round(track_score, 2),
                "weighted_contribution": round(track_score * SMART_MATCH_WEIGHTS["TRACK_RECORD"], 2),
                "evidence": track_ev,
            },
            {
                "dimension": "capacity_fit",
                "label": "Availability & Capacity Fit",
                "weight": SMART_MATCH_WEIGHTS["CAPACITY_FIT"],
                "raw_score": round(capacity_score, 2),
                "weighted_contribution": round(capacity_score * SMART_MATCH_WEIGHTS["CAPACITY_FIT"], 2),
                "evidence": capacity_ev,
            },
            {
                "dimension": "credibility",
                "label": "Verification & Credibility",
                "weight": SMART_MATCH_WEIGHTS["CREDIBILITY"],
                "raw_score": round(cred_score, 2),
                "weighted_contribution": round(cred_score * SMART_MATCH_WEIGHTS["CREDIBILITY"], 2),
                "evidence": cred_ev,
            },
        ]

        total_score = round(sum(item["weighted_contribution"] for item in breakdown), 2)
        if total_score < min_score:
            continue

        # Coverage measures how rich the organization's profile data is
        signals_present = sum([
            1 if domain_tokens else 0,
            1 if cap_tokens else 0,
            1 if (org.district and org.district != "General") else 0,
            1 if resource_tokens else 0,
            1 if org.verified_status == "verified" else 0,
        ])
        score_coverage = round(signals_present / 5.0, 2)
        match_category = classify_match_category(total_score)
        confidence_level = classify_confidence_level(score_coverage)
        collab_type = _recommend_collaboration_type(org, matched_caps)

        why_parts = []
        if domain_ev:
            why_parts.append(f"Domain fit: {', '.join(domain_ev[:2])}")
        if matched_caps:
            why_parts.append(f"Matched capabilities: {', '.join(matched_caps[:3])}")
        if geo_score >= 80:
            why_parts.append(f"Local proximity ({org.district})")
        if sup_ev:
            why_parts.append(sup_ev[0])
        if org.verified_status == "verified" or (org.verified_status or "").upper() == "VERIFIED":
            why_parts.append("Verified partner")
        if ver_counts["verified"] or ver_counts["unverified"]:
            why_parts.append(
                f"Capabilities: {ver_counts['verified']} verified, {ver_counts['unverified']} unverified/pending"
            )
        why_recommended = " | ".join(why_parts) or "Baseline civic domain alignment"

        prev_rev = existing_reviews.get(org.id, {})
        scored.append({
            "challenge_id": challenge.id,
            "organization_id": org.id,
            "organization_name": org.name,
            "org_type": org.org_type,
            "verified_status": org.verified_status,
            "aishe_linked": bool(org.aishe_university_id or org.aishe_college_id),
            "district": org.district,
            "state": org.state,
            "is_sample_data": org.is_sample_data,
            "total_score": total_score,
            "match_category": match_category,
            "confidence_level": confidence_level,
            "score_coverage": score_coverage,
            "domain_match_score": domain_score,
            "capability_match_score": cap_score,
            "geographic_proximity_score": geo_score,
            "resource_readiness_score": res_score,
            "support_fit_score": sup_score,
            "track_record_score": track_score,
            "capacity_fit_score": capacity_score,
            "credibility_score": cred_score,
            "matched_capabilities": matched_caps,
            "missing_capabilities": missing_caps,
            "recommended_collaboration_type": collab_type,
            "dimension_breakdown": breakdown,
            "why_recommended": why_recommended,
            "algorithm_version": SMART_MATCH_VERSION,
            "admin_status": prev_rev.get("admin_status", "pending_review"),
            "reviewed_by_id": prev_rev.get("reviewed_by_id"),
            "reviewed_at": prev_rev.get("reviewed_at"),
            "review_notes": prev_rev.get("review_notes"),
        })

    scored.sort(key=lambda r: (r["total_score"], r["credibility_score"]), reverse=True)

    # Persist into smart_match_recommendations
    db.query(SmartMatchRecommendation).filter(SmartMatchRecommendation.challenge_id == challenge.id).delete()
    db.flush()

    persisted: list[dict[str, Any]] = []
    for idx, item in enumerate(scored, start=1):
        rec = SmartMatchRecommendation(
            challenge_id=challenge.id,
            organization_id=item["organization_id"],
            org_type=item["org_type"],
            total_score=item["total_score"],
            match_category=item["match_category"],
            confidence_level=item["confidence_level"],
            score_coverage=item["score_coverage"],
            domain_match_score=item["domain_match_score"],
            capability_match_score=item["capability_match_score"],
            geographic_proximity_score=item["geographic_proximity_score"],
            resource_readiness_score=item["resource_readiness_score"],
            support_fit_score=item["support_fit_score"],
            track_record_score=item["track_record_score"],
            capacity_fit_score=item["capacity_fit_score"],
            credibility_score=item["credibility_score"],
            rank=idx,
            matched_capabilities=item["matched_capabilities"],
            missing_capabilities=item["missing_capabilities"],
            recommended_collaboration_type=item["recommended_collaboration_type"],
            dimension_breakdown=item["dimension_breakdown"],
            why_recommended=item["why_recommended"],
            algorithm_version=SMART_MATCH_VERSION,
            admin_status=item["admin_status"],
            reviewed_by_id=item["reviewed_by_id"],
            reviewed_at=item["reviewed_at"],
            review_notes=item["review_notes"],
        )
        db.add(rec)
        db.flush()
        item["id"] = rec.id
        item["rank"] = idx
        persisted.append(item)

    db.commit()
    return persisted


def get_matching_eligibility_diagnostics(db: Session) -> dict[str, Any]:
    """Explain why partners are or are not eligible for Smart Matching."""
    total = db.query(func.count(Organization.id)).scalar() or 0
    verified = (
        db.query(func.count(Organization.id))
        .filter(func.upper(Organization.verified_status) == "VERIFIED", Organization.available_for_matching.is_(True))
        .scalar()
        or 0
    )
    pending = (
        db.query(func.count(Organization.id))
        .filter(func.upper(Organization.verified_status).in_(["PENDING_VERIFICATION", "PENDING", "DRAFT"]))
        .scalar()
        or 0
    )
    excluded = (
        db.query(func.count(Organization.id))
        .filter(func.upper(Organization.verified_status).in_(["REJECTED", "SUSPENDED"]))
        .scalar()
        or 0
    )
    if total == 0:
        reason = "No Partner Organizations are registered yet. Register institutions from the AISHE Directory or onboard industry/startup partners."
    elif verified == 0 and pending > 0:
        reason = f"{pending} partner organization(s) are pending verification. Verify partner profiles in Partners to enable verified matching."
    elif verified == 0:
        reason = "No eligible active partner organizations match the selected filters."
    else:
        reason = f"{verified} verified partner organization(s) are eligible for matching."
    return {
        "total_registered_partners": total,
        "verified_eligible_partners": verified,
        "pending_or_draft_partners": pending,
        "excluded_rejected_or_suspended": excluded,
        "summary": reason,
    }


def discover_aishe_institutions_for_challenge(
    db: Session,
    challenge: InnovationChallenge,
    *,
    limit: int = 12,
    state_filter: Optional[str] = None,
) -> list[dict[str, Any]]:
    """Surface unregistered AISHE universities/colleges as Outreach Candidates using ONLY real AISHE fields."""
    district_clean = (challenge.district or "").strip()
    has_specific_district = bool(district_clean and district_clean.lower() != "general")

    linked_uni_ids = {
        row[0] for row in db.query(Organization.aishe_university_id).filter(Organization.aishe_university_id.isnot(None)).all()
    }
    linked_col_ids = {
        row[0] for row in db.query(Organization.aishe_college_id).filter(Organization.aishe_college_id.isnot(None)).all()
    }

    uni_q = db.query(AISHEUniversity)
    if state_filter:
        uni_q = uni_q.filter(func.lower(AISHEUniversity.state) == state_filter.strip().lower())

    if has_specific_district:
        unis = uni_q.filter(func.lower(AISHEUniversity.district) == district_clean.lower()).limit(limit * 2).all()
        if len(unis) < limit:
            # Supplement with state-wide or technical universities if district has few entries
            extra = uni_q.order_by(AISHEUniversity.name.asc()).limit(limit * 2).all()
            seen = {u.id for u in unis}
            for u in extra:
                if u.id not in seen:
                    unis.append(u)
                    seen.add(u.id)
    else:
        # When challenge district is "General", surface real AISHE universities ordered deterministically
        # prioritizing technical/public/private research institutions with official website data
        unis = uni_q.order_by(AISHEUniversity.name.asc()).limit(100).all()

    outreach: list[dict[str, Any]] = []
    domain_lower = (challenge.domain or "").lower()
    for u in unis:
        if u.id in linked_uni_ids:
            continue
        reasons: list[str] = []
        score = 20.0
        if has_specific_district and u.district and u.district.strip().lower() == district_clean.lower():
            reasons.append(f"Located in target district ({u.district})")
            score += 45.0
        elif u.state:
            reasons.append(f"Located in {u.state}" + (f" ({u.district})" if u.district else ""))
            score += 15.0
        utype = (u.university_type or "").lower()
        if any(k in utype for k in ("technical", "engineering", "technology", "science", "agriculture", "medical")):
            reasons.append(f"Institution category: {u.university_type}")
            score += 20.0
        elif u.university_type:
            reasons.append(f"AISHE category: {u.university_type}")
            score += 10.0
        if u.website:
            score += 5.0
        if any(k in u.name.lower() for k in ("tech", "engineering", "science", "envir", "agri")) or (
            domain_lower and any(w in u.name.lower() for w in domain_lower.split() if len(w) > 3)
        ):
            reasons.append("Institution name suggests relevant academic scope (unverified)")
            score += 10.0

        outreach.append({
            "aishe_kind": "university",
            "aishe_id": u.id,
            "aishe_code": u.aishe_code,
            "name": u.name,
            "district": u.district,
            "state": u.state,
            "website": u.website,
            "establishment_year": u.establishment_year,
            "institution_type": u.university_type or "University",
            "specialization": None,
            "is_registered_partner": False,
            "outreach_label": "AISHE Outreach Candidate — Not a Registered Partner",
            "outreach_score": round(min(100.0, score), 1),
            "match_reasons": reasons or ["Official AISHE directory institution"],
            "data_limitation_note": "AISHE directory confirms institution identity and location only; departments, labs, and capabilities are not yet registered.",
        })

    outreach.sort(key=lambda x: (x["outreach_score"], x["name"]), reverse=True)
    outreach = outreach[:limit]

    if has_specific_district and len(outreach) < limit:
        cols = (
            db.query(AISHECollege)
            .filter(func.lower(AISHECollege.district) == district_clean.lower())
            .limit(limit - len(outreach))
            .all()
        )
        for c in cols:
            if c.id in linked_col_ids or len(outreach) >= limit:
                continue
            outreach.append({
                "aishe_kind": "college",
                "aishe_id": c.id,
                "aishe_code": c.aishe_code,
                "name": c.name,
                "district": c.district,
                "state": c.state,
                "website": c.website,
                "establishment_year": None,
                "institution_type": c.college_type or "College",
                "specialization": None,
                "is_registered_partner": False,
                "outreach_label": "AISHE Outreach Candidate — Not a Registered Partner",
                "outreach_score": 50.0,
                "match_reasons": [f"Located in target district ({c.district})"],
                "data_limitation_note": "AISHE college directory record only; technical capabilities not yet registered.",
            })
    return outreach[:limit]
