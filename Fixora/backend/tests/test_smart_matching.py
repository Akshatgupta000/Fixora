"""Integration and RBAC security tests for the Smart Matching & Collaboration System."""

from app.models.aishe import AISHEUniversity
from app.models.models import (
    AuditEvent,
    FacultyProfile,
    Feedback,
    IndustryCapability,
    InnovationChallenge,
    Laboratory,
    Organization,
    ProblemCluster,
    UniversityDepartment,
)


def _seed_matching_world(db_session, admin_user):
    aishe_u = AISHEUniversity(
        aishe_code="U-0999",
        name="State Engineering University",
        state="Karnataka",
        district="Bengaluru Urban",
        university_type="State Public University",
    )
    aishe_unregistered = AISHEUniversity(
        aishe_code="U-0998",
        name="Unregistered Local Institute",
        state="Karnataka",
        district="Bengaluru Urban",
        university_type="Private University",
    )
    db_session.add_all([aishe_u, aishe_unregistered])
    db_session.flush()

    univ = Organization(
        name="State Engineering University",
        org_type="university",
        verified_status="verified",
        district="Bengaluru Urban",
        state="Karnataka",
        latitude=12.9716,
        longitude=77.5946,
        areas_of_expertise=["Water & Sanitation", "IoT Water Sensors", "Hydrology"],
        available_resources=["Water Quality Lab"],
        aishe_university_id=aishe_u.id,
        capacity_status="available",
        max_active_projects=5,
        available_for_matching=True,
    )
    startup = Organization(
        name="AquaSense Startup",
        org_type="startup",
        verified_status="verified",
        district="Bengaluru Urban",
        state="Karnataka",
        latitude=12.98,
        longitude=77.60,
        areas_of_expertise=["Water & Sanitation", "IoT Water Sensors"],
        capacity_status="available",
        available_for_matching=True,
    )
    unrelated = Organization(
        name="Remote Textile Co",
        org_type="industry_company",
        verified_status="pending",
        district="Jaipur",
        state="Rajasthan",
        areas_of_expertise=["Textiles"],
        capacity_status="unavailable",
        available_for_matching=True,
    )
    db_session.add_all([univ, startup, unrelated])
    db_session.flush()

    db_session.add(UniversityDepartment(organization_id=univ.id, name="Civil & Environmental Engineering", code="CEE"))
    db_session.add(
        FacultyProfile(
            organization_id=univ.id,
            name="Dr. Rao",
            designation="Professor",
            expertise_areas=["IoT Water Sensors", "Water Quality Testing", "GIS Mapping"],
            research_interests=["Hydrology"],
            publication_count=20,
            previous_deployment_count=3,
        )
    )
    db_session.add(
        Laboratory(
            organization_id=univ.id,
            name="Hydrology & Sensor Lab",
            code="HSL",
            capabilities=["Water Quality Testing", "IoT Water Sensors"],
            equipment_list=["Spectrometer", "Flow Meters"],
        )
    )
    db_session.add(
        IndustryCapability(
            organization_id=startup.id,
            domains=["Water & Sanitation", "IoT Water Sensors"],
            tech_stack=["GIS Mapping", "Cloud Telemetry"],
            mentorship_available=True,
            funding_available=False,
            api_access_available=True,
            equipment_available=True,
            deployment_support=True,
        )
    )

    cluster = ProblemCluster(
        name="Ward 12 Water Contamination",
        summary="Recurring drinking water pipeline leak and contamination complaints in Ward 12.",
        domain="Water & Sanitation",
        district="Bengaluru Urban",
        priority="high",
        status="approved",
        raw_total_population=1200,
        deduplicated_population=900,
    )
    db_session.add(cluster)
    db_session.commit()
    return univ, startup, unrelated, cluster


def test_smart_matching_end_to_end_and_rbac(client, db_session, admin_headers, citizen_headers, admin_user):
    univ, startup, unrelated, cluster = _seed_matching_world(db_session, admin_user)

    # 1. Citizen cannot extract capabilities, generate challenge, or run matching
    r = client.post(
        "/api/v1/matching/extract-capabilities",
        headers=citizen_headers,
        json={"title": "Pipeline leak", "description": "Severe drinking water pipeline leak in ward 12"},
    )
    assert r.status_code == 403

    r = client.post(
        "/api/v1/matching/challenges/from-source",
        headers=citizen_headers,
        json={"cluster_id": cluster.id},
    )
    assert r.status_code == 403

    # 2. Admin generates challenge from cluster with extracted capabilities
    r = client.post(
        "/api/v1/matching/challenges/from-source",
        headers=admin_headers,
        json={"cluster_id": cluster.id},
    )
    assert r.status_code == 201
    challenge = r.json()
    assert challenge["domain"] == "Water & Sanitation"
    assert len(challenge["required_capabilities"]) >= 3

    # 3. Citizen cannot run smart matching or legacy matching
    r = client.post(f"/api/v1/matching/challenges/{challenge['id']}/run", headers=citizen_headers, json={})
    assert r.status_code == 403
    r = client.post(f"/api/v1/challenges/{challenge['id']}/match-universities", headers=citizen_headers)
    assert r.status_code == 403

    # 4. Admin runs 8-dimension smart matching
    r = client.post(f"/api/v1/matching/challenges/{challenge['id']}/run", headers=admin_headers, json={})
    assert r.status_code == 200
    body = r.json()
    assert body["total_matches"] == 3
    matches = body["matches"]
    assert matches[0]["organization_id"] == univ.id
    assert matches[0]["total_score"] >= 75.0
    assert matches[0]["match_category"] == "STRONG_MATCH"
    assert matches[0]["aishe_linked"] is True
    assert len(matches[0]["dimension_breakdown"]) == 8
    weight_sum = round(sum(d["weight"] for d in matches[0]["dimension_breakdown"]), 2)
    assert weight_sum == 1.0
    assert matches[-1]["organization_id"] == unrelated.id
    assert matches[-1]["total_score"] < matches[0]["total_score"]

    # AISHE outreach discovery surfaces unregistered nearby institution
    outreach = body["aishe_outreach"]
    assert any(item["aishe_code"] == "U-0998" and item["is_registered_partner"] is False for item in outreach)

    top_match_id = matches[0]["id"]

    # 5. Citizen cannot review match or initiate collaboration
    r = client.patch(
        f"/api/v1/matching/recommendations/{top_match_id}/review",
        headers=citizen_headers,
        json={"admin_status": "approved"},
    )
    assert r.status_code == 403

    # 6. Admin approves match and initiates collaboration
    r = client.patch(
        f"/api/v1/matching/recommendations/{top_match_id}/review",
        headers=admin_headers,
        json={"admin_status": "approved", "review_notes": "Strong hydrology lab fit"},
    )
    assert r.status_code == 200
    assert r.json()["admin_status"] == "approved"

    r = client.post(
        f"/api/v1/matching/recommendations/{top_match_id}/collaborate",
        headers=admin_headers,
        json={
            "collaboration_type": "RESEARCH",
            "description": "Water quality sensor pilot with State Engineering University",
            "resource_commitment": "Hydrology Lab + 2 faculty mentors",
            "auto_approve": False,
        },
    )
    assert r.status_code == 201
    collab = r.json()
    assert collab["status"] == "PENDING_APPROVAL"
    collab_id = collab["id"]

    # 7. Collaboration workflow transitions & automatic Project creation
    for next_status, create_proj in [
        ("APPROVED", False),
        ("ACCEPTED_BY_PARTNER", False),
        ("IN_PROGRESS", True),
        ("PILOT", False),
        ("COMPLETED", False),
    ]:
        r = client.patch(
            f"/api/v1/matching/collaborations/{collab_id}/status",
            headers=admin_headers,
            json={"status": next_status, "create_project": create_proj},
        )
        assert r.status_code == 200
        collab = r.json()
        assert collab["status"] == next_status

    assert collab["project_id"] is not None
    project_id = collab["project_id"]

    # Invalid transition from COMPLETED -> APPROVED should fail
    r = client.patch(
        f"/api/v1/matching/collaborations/{collab_id}/status",
        headers=admin_headers,
        json={"status": "APPROVED"},
    )
    assert r.status_code == 400

    # 8. Impact assessment with measurement_stage -> VERIFIED
    r = client.post(
        f"/api/v1/projects/{project_id}/impact",
        headers=admin_headers,
        json={
            "target_population": 900,
            "raw_beneficiaries_count": 700,
            "verified_beneficiaries_count": 650,
            "baseline_value": 100.0,
            "post_deployment_value": 25.0,
            "citizen_satisfaction_avg": 4.5,
            "has_sustainability_plan": True,
            "is_deployment_active": True,
            "measurement_stage": "MEASURED",
            "methodology_notes": "Ward 12 IoT sensor logs over 30 days",
        },
    )
    assert r.status_code == 201
    ia_id = r.json()["id"]

    r = client.post(
        f"/api/v1/projects/impact/{ia_id}/verify",
        headers=admin_headers,
        json={"status": "verified", "verification_notes": "Verified against municipal water logs"},
    )
    assert r.status_code == 200

    detail = client.get(f"/api/v1/projects/{project_id}", headers=admin_headers).json()
    assert detail["impact_assessments"][0]["measurement_stage"] == "VERIFIED"

    # Audit trail check
    audit_actions = {ev.action for ev in db_session.query(AuditEvent).all()}
    assert "SMART_MATCHING_EXECUTED" in audit_actions
    assert "SMART_MATCH_REVIEWED" in audit_actions
    assert "COLLABORATION_INITIATED" in audit_actions
    assert "COLLABORATION_STATUS_UPDATED" in audit_actions
