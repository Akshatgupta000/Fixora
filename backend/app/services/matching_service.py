import math
from typing import Any, Optional

from sqlalchemy.orm import Session, joinedload

from app.models.models import (
    IndustryRecommendation,
    InnovationChallenge,
    Organization,
    UniversityRecommendation,
)

UNIVERSITY_MATCH_WEIGHTS = {
    "FACULTY_EXPERTISE": 0.30,
    "DEPARTMENT": 0.20,
    "PREVIOUS_PROJECTS": 0.20,
    "LABORATORY_CAPABILITY": 0.15,
    "PREVIOUS_SUCCESS": 0.10,
    "GEOGRAPHICAL_SUITABILITY": 0.05,
}

INDUSTRY_MATCH_WEIGHTS = {
    "TECH_EXPERTISE": 0.30,
    "MENTORSHIP": 0.20,
    "TECH_APIS": 0.15,
    "FUNDING": 0.15,
    "EQUIPMENT": 0.10,
    "DEPLOYMENT_GEOGRAPHY": 0.10,
}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(d_lon / 2) ** 2
    )
    return r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def score_geographic_suitability(
    prob_lat: Optional[float],
    prob_lon: Optional[float],
    prob_district: Optional[str],
    inst_lat: Optional[float],
    inst_lon: Optional[float],
    inst_district: Optional[str],
) -> float:
    if prob_district and inst_district and prob_district.strip().lower() == inst_district.strip().lower():
        return 100.0
    if prob_lat is not None and prob_lon is not None and inst_lat is not None and inst_lon is not None:
        dist = haversine_km(prob_lat, prob_lon, inst_lat, inst_lon)
        if dist <= 25:
            return 95.0
        if dist <= 50:
            return 85.0
        if dist <= 100:
            return 70.0
        if dist <= 200:
            return 50.0
        if dist <= 400:
            return 30.0
        return 15.0
    return 50.0


def match_universities_for_challenge(db: Session, challenge: InnovationChallenge) -> list[dict[str, Any]]:
    universities = (
        db.query(Organization)
        .options(
            joinedload(Organization.departments),
            joinedload(Organization.faculty_profiles),
            joinedload(Organization.laboratories),
        )
        .filter(Organization.org_type == "university")
        .all()
    )

    req_exp_lower = [e.lower() for e in (challenge.required_expertise or [])]
    domain_lower = (challenge.domain or "").lower()
    sub_lower = (challenge.subdomain or "").lower()

    results: list[dict[str, Any]] = []
    for univ in universities:
        # 1. Faculty Expertise (30%)
        matched_skills: list[str] = []
        for fac in univ.faculty_profiles:
            fac_skills = [s.lower() for s in (*(fac.expertise_areas or []), *(fac.research_interests or []))]
            for req in req_exp_lower:
                if any(req in fs or fs in req for fs in fac_skills):
                    matched_skills.append(req)
        unique_skills = sorted(set(matched_skills))
        faculty_score = min(100.0, round((len(unique_skills) / len(req_exp_lower)) * 100)) if req_exp_lower else 50.0

        # 2. Department Relevance (20%)
        matching_depts: list[str] = []
        for dept in univ.departments:
            d_name = dept.name.lower()
            if (
                domain_lower in d_name
                or ("water" in domain_lower and any(k in d_name for k in ("civil", "environmental", "water")))
                or ("agri" in domain_lower and any(k in d_name for k in ("agri", "bio")))
                or ("health" in domain_lower and any(k in d_name for k in ("bio", "medical", "pharm")))
                or ("public" in domain_lower and any(k in d_name for k in ("civil", "urban", "electrical")))
                or (sub_lower and sub_lower in d_name)
            ):
                matching_depts.append(dept.name)
        dept_score = min(100.0, 60.0 + len(matching_depts) * 20.0) if matching_depts else 20.0

        # 3. Previous Projects / Research Track Record (20%)
        total_pubs = sum(f.publication_count or 0 for f in univ.faculty_profiles)
        prev_proj_score = float(min(100, round(min(50, total_pubs) * 2)))

        # 4. Laboratory Capability (15%)
        matching_labs: list[str] = []
        for lab in univ.laboratories:
            lab_text = f"{lab.name} {' '.join(lab.capabilities or [])} {' '.join(lab.equipment_list or [])}".lower()
            if any(req in lab_text for req in req_exp_lower) or domain_lower in lab_text:
                matching_labs.append(lab.name)
        lab_score = min(100.0, 50.0 + len(matching_labs) * 25.0) if matching_labs else 15.0

        # 5. Deployment History (10%)
        deployments = sum(f.previous_deployment_count or 0 for f in univ.faculty_profiles)
        success_score = float(min(100, deployments * 20))

        # 6. Geography (5%)
        geo_score = score_geographic_suitability(
            challenge.latitude, challenge.longitude, challenge.district,
            univ.latitude, univ.longitude, univ.district,
        )

        fac_contr = round(faculty_score * UNIVERSITY_MATCH_WEIGHTS["FACULTY_EXPERTISE"], 2)
        dept_contr = round(dept_score * UNIVERSITY_MATCH_WEIGHTS["DEPARTMENT"], 2)
        proj_contr = round(prev_proj_score * UNIVERSITY_MATCH_WEIGHTS["PREVIOUS_PROJECTS"], 2)
        lab_contr = round(lab_score * UNIVERSITY_MATCH_WEIGHTS["LABORATORY_CAPABILITY"], 2)
        succ_contr = round(success_score * UNIVERSITY_MATCH_WEIGHTS["PREVIOUS_SUCCESS"], 2)
        geo_contr = round(geo_score * UNIVERSITY_MATCH_WEIGHTS["GEOGRAPHICAL_SUITABILITY"], 2)
        total_score = round(fac_contr + dept_contr + proj_contr + lab_contr + succ_contr + geo_contr, 2)

        coverage_count = 6 - (1 if not univ.faculty_profiles else 0) - (1 if not univ.laboratories else 0) - (1 if not univ.departments else 0)
        score_coverage = round(coverage_count / 6.0, 2)

        why_parts = []
        if matching_depts:
            why_parts.append(f"Departments: {', '.join(matching_depts)}")
        if unique_skills:
            why_parts.append(f"Faculty Expertise: {', '.join(unique_skills)}")
        if matching_labs:
            why_parts.append(f"Laboratories: {', '.join(matching_labs)}")
        if deployments > 0:
            why_parts.append(f"{deployments} prior civic deployments")
        if geo_score >= 80:
            why_parts.append(f"Local proximity ({univ.district})")
        why_recommended = " | ".join(why_parts) or "Institutional alignment with regional domain needs"

        factor_breakdown = [
            {"factor": "facultyExpertise", "name": "Faculty Expertise", "weight": 0.30, "rawScore": faculty_score, "contribution": fac_contr, "evidence": unique_skills},
            {"factor": "department", "name": "Department Relevance", "weight": 0.20, "rawScore": dept_score, "contribution": dept_contr, "evidence": matching_depts},
            {"factor": "previousProjects", "name": "Research Track Record", "weight": 0.20, "rawScore": prev_proj_score, "contribution": proj_contr, "evidence": [f"{total_pubs} publications"]},
            {"factor": "laboratoryCapability", "name": "Laboratory Capability", "weight": 0.15, "rawScore": lab_score, "contribution": lab_contr, "evidence": matching_labs},
            {"factor": "previousSuccess", "name": "Deployment Experience", "weight": 0.10, "rawScore": success_score, "contribution": succ_contr, "evidence": [f"{deployments} deployments"]},
            {"factor": "geographicalSuitability", "name": "Geographic Proximity", "weight": 0.05, "rawScore": geo_score, "contribution": geo_contr, "evidence": [univ.district]},
        ]

        results.append({
            "university_id": univ.id,
            "university_name": univ.name,
            "district": univ.district,
            "is_sample_data": univ.is_sample_data,
            "total_score": total_score,
            "score_coverage": score_coverage,
            "faculty_expertise_score": faculty_score,
            "department_score": dept_score,
            "previous_project_score": prev_proj_score,
            "laboratory_score": lab_score,
            "success_score": success_score,
            "geography_score": geo_score,
            "factor_breakdown": factor_breakdown,
            "why_recommended": why_recommended,
        })

    results.sort(key=lambda r: r["total_score"], reverse=True)
    db.query(UniversityRecommendation).filter(UniversityRecommendation.challenge_id == challenge.id).delete()
    for idx, item in enumerate(results, start=1):
        item["rank"] = idx
        db.add(
            UniversityRecommendation(
                challenge_id=challenge.id,
                university_id=item["university_id"],
                total_score=item["total_score"],
                score_coverage=item["score_coverage"],
                faculty_expertise_score=item["faculty_expertise_score"],
                department_score=item["department_score"],
                previous_project_score=item["previous_project_score"],
                laboratory_score=item["laboratory_score"],
                success_score=item["success_score"],
                geography_score=item["geography_score"],
                rank=idx,
                factor_breakdown=item["factor_breakdown"],
                why_recommended=item["why_recommended"],
            )
        )
    db.commit()
    return results


def match_industry_for_challenge(db: Session, challenge: InnovationChallenge) -> list[dict[str, Any]]:
    partners = (
        db.query(Organization)
        .options(joinedload(Organization.industry_capability))
        .filter(Organization.org_type.in_(["industry_company", "startup", "csr_org"]))
        .all()
    )
    req_lower = [e.lower() for e in (challenge.required_expertise or [])]

    results: list[dict[str, Any]] = []
    for org in partners:
        cap = org.industry_capability
        domains = cap.domains if cap else (org.areas_of_expertise or [])
        tech_stack = cap.tech_stack if cap else []
        skills = [s.lower() for s in (*domains, *tech_stack)]
        matched = [req for req in req_lower if any(req in sk or sk in req for sk in skills)]
        tech_score = min(100.0, round((len(matched) / len(req_lower)) * 100)) if req_lower else 60.0

        mentor_score = 100.0 if (cap and cap.mentorship_available) else 20.0
        api_score = 100.0 if (cap and cap.api_access_available) else 30.0
        funding_score = 100.0 if (cap and cap.funding_available) else 30.0
        equip_score = 100.0 if (cap and cap.equipment_available) else 25.0
        geo_score = score_geographic_suitability(
            challenge.latitude, challenge.longitude, challenge.district,
            org.latitude, org.longitude, org.district,
        )
        deploy_score = (geo_score * 0.5 + 50.0) if (cap and cap.deployment_support) else (geo_score * 0.5)

        total_score = round(
            tech_score * INDUSTRY_MATCH_WEIGHTS["TECH_EXPERTISE"]
            + mentor_score * INDUSTRY_MATCH_WEIGHTS["MENTORSHIP"]
            + api_score * INDUSTRY_MATCH_WEIGHTS["TECH_APIS"]
            + funding_score * INDUSTRY_MATCH_WEIGHTS["FUNDING"]
            + equip_score * INDUSTRY_MATCH_WEIGHTS["EQUIPMENT"]
            + deploy_score * INDUSTRY_MATCH_WEIGHTS["DEPLOYMENT_GEOGRAPHY"],
            2,
        )

        reasons = []
        if cap and cap.mentorship_available:
            reasons.append("Mentorship available")
        if cap and cap.funding_available:
            reasons.append("CSR / Innovation Funding")
        if cap and cap.api_access_available:
            reasons.append("API / Cloud Tools")
        if cap and cap.deployment_support:
            reasons.append("Field deployment assistance")
        why_recommended = " | ".join(reasons) or "Industry domain alignment"

        results.append({
            "industry_org_id": org.id,
            "industry_org_name": org.name,
            "org_type": org.org_type,
            "district": org.district,
            "is_sample_data": org.is_sample_data,
            "total_score": total_score,
            "tech_expertise_score": tech_score,
            "mentorship_score": mentor_score,
            "funding_score": funding_score,
            "equipment_score": equip_score,
            "deployment_score": deploy_score,
            "geography_score": geo_score,
            "why_recommended": why_recommended,
            "factor_breakdown": [
                {"factor": "techExpertise", "score": tech_score, "weight": 0.30},
                {"factor": "mentorship", "score": mentor_score, "weight": 0.20},
                {"factor": "techApis", "score": api_score, "weight": 0.15},
                {"factor": "funding", "score": funding_score, "weight": 0.15},
                {"factor": "equipment", "score": equip_score, "weight": 0.10},
                {"factor": "deploymentGeography", "score": deploy_score, "weight": 0.10},
            ],
        })

    results.sort(key=lambda r: r["total_score"], reverse=True)
    db.query(IndustryRecommendation).filter(IndustryRecommendation.challenge_id == challenge.id).delete()
    for idx, item in enumerate(results, start=1):
        item["rank"] = idx
        db.add(
            IndustryRecommendation(
                challenge_id=challenge.id,
                industry_org_id=item["industry_org_id"],
                total_score=item["total_score"],
                tech_expertise_score=item["tech_expertise_score"],
                mentorship_score=item["mentorship_score"],
                funding_score=item["funding_score"],
                equipment_score=item["equipment_score"],
                deployment_score=item["deployment_score"],
                geography_score=item["geography_score"],
                rank=idx,
                factor_breakdown=item["factor_breakdown"],
                why_recommended=item["why_recommended"],
            )
        )
    db.commit()
    return results

