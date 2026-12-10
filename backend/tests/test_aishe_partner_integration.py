"""Tests for AISHE -> Partner Organization -> Verification -> Capabilities -> Smart Matching."""

from app.models.aishe import AISHEUniversity
from app.models.models import AuditEvent, InnovationChallenge


def _seed_lpu_and_challenge(db_session, admin_user):
    lpu = AISHEUniversity(
        aishe_code="U-0379",
        name="Lovely Professional University",
        state="Punjab",
        district="Kapurthala",
        university_type="State Private University",
        establishment_year=2005,
        location="Phagwara",
    )
    outreach_uni = AISHEUniversity(
        aishe_code="U-0380",
        name="Punjab Technical University",
        state="Punjab",
        district="Kapurthala",
        university_type="State Public Technical University",
        establishment_year=1997,
    )
    db_session.add_all([lpu, outreach_uni])
    db_session.flush()

    challenge = InnovationChallenge(
        reference_number="CHG-GARB01",
        title="Public Works: Garbage Not Collected in Residential Area",
        description="Recurring solid waste accumulation and uncollected garbage in residential wards.",
        domain="Waste & Environment",
        subdomain="Solid Waste & Air Quality",
        district="General",
        priority="high",
        created_by_id=admin_user.id,
        status="open",
        required_expertise=["Waste-to-Energy", "Route Optimization", "Environmental Engineering"],
        required_capabilities=["Waste-to-Energy", "Route Optimization", "Environmental Engineering"],
    )
    db_session.add(challenge)
    db_session.commit()
    return lpu, outreach_uni, challenge


def test_aishe_to_partner_verification_capabilities_and_matching(
    client, db_session, admin_headers, citizen_headers, admin_user
):
    lpu, outreach_uni, challenge = _seed_lpu_and_challenge(db_session, admin_user)

    # 1. AISHE university detail retrieval by code and numeric ID
    r = client.get("/api/v1/aishe/universities/U-0379")
    assert r.status_code == 200
    lpu_data = r.json()
    assert lpu_data["name"] == "Lovely Professional University"
    assert lpu_data["aishe_code"] == "U-0379"
    assert lpu_data["state"] == "Punjab"
    assert lpu_data["district"] == "Kapurthala"
    assert lpu_data["establishment_year"] == 2005
    assert lpu_data["registered_organization_id"] is None

    r_id = client.get(f"/api/v1/aishe/universities/{lpu.id}")
    assert r_id.status_code == 200
    assert r_id.json()["aishe_code"] == "U-0379"

    # 2. Citizen cannot register AISHE institution as Partner Organization
    r = client.post(
        f"/api/v1/organizations/from-aishe/{lpu.id}",
        headers=citizen_headers,
        json={"website": "https://www.lpu.in"},
    )
    assert r.status_code == 403

    # 3. Admin registers LPU from AISHE (prefills AISHE fields, starts PENDING_VERIFICATION, no fabricated capabilities)
    r = client.post(
        f"/api/v1/organizations/from-aishe/{lpu.id}",
        headers=admin_headers,
        json={
            "website": "https://www.lpu.in",
            "contact_email": "partnerships@lpu.in",
            "areas_of_expertise": ["Environmental Engineering"],
            "capacity_status": "available",
            "max_active_projects": 4,
        },
    )
    assert r.status_code == 201
    org = r.json()
    org_id = org["id"]
    assert org["name"] == "Lovely Professional University"
    assert org["state"] == "Punjab"
    assert org["district"] == "Kapurthala"
    assert org["aishe_university_id"] == lpu.id
    assert org["verified_status"] == "PENDING_VERIFICATION"
    assert org["departments"] == []
    assert org["laboratories"] == []

    # 4. AISHE detail & list now reflect registered_organization_id
    r = client.get("/api/v1/aishe/universities/U-0379")
    assert r.status_code == 200
    assert r.json()["registered_organization_id"] == org_id
    assert r.json()["registered_verification_status"] == "PENDING_VERIFICATION"

    # 5. Duplicate registration prevention (409 Conflict) & idempotent mode
    r_dup = client.post(
        f"/api/v1/organizations/from-aishe/{lpu.aishe_code}",
        headers=admin_headers,
        json={},
    )
    assert r_dup.status_code == 409

    r_idem = client.post(
        f"/api/v1/organizations/from-aishe/{lpu.id}",
        headers=admin_headers,
        json={"idempotent": True},
    )
    assert r_idem.status_code == 201
    assert r_idem.json()["id"] == org_id

    # 6. Citizen cannot add capabilities, edit org, or verify org
    assert client.post(
        f"/api/v1/organizations/{org_id}/departments",
        headers=citizen_headers,
        json={"name": "Civil Engineering", "code": "CE"},
    ).status_code == 403
    assert client.patch(
        f"/api/v1/organizations/{org_id}/verification",
        headers=citizen_headers,
        json={"status": "VERIFIED"},
    ).status_code == 403

    # 7. Admin adds genuine department & lab capabilities (with source/verification metadata)
    r = client.post(
        f"/api/v1/organizations/{org_id}/departments",
        headers=admin_headers,
        json={"name": "School of Civil Engineering", "code": "SCE"},
    )
    assert r.status_code == 201
    assert r.json()["source"] == "organization_profile"
    assert r.json()["verification_status"] == "PENDING"

    r = client.post(
        f"/api/v1/organizations/{org_id}/laboratories",
        headers=admin_headers,
        json={
            "name": "Environmental Testing Lab",
            "code": "ETL",
            "capabilities": ["Environmental Engineering"],
            "equipment_list": ["Air Quality Monitor"],
        },
    )
    assert r.status_code == 201

    # 8. Admin verifies organization
    r = client.patch(
        f"/api/v1/organizations/{org_id}/verification",
        headers=admin_headers,
        json={"status": "VERIFIED", "verification_notes": "Verified institutional profile & lab records"},
    )
    assert r.status_code == 200
    assert r.json()["verified_status"] == "VERIFIED"
    assert r.json()["verified_by_id"] == admin_user.id

    # 9. Smart Matching evaluates LPU strictly on actual registered capabilities (no fabricated high score)
    r = client.post(
        f"/api/v1/matching/challenges/{challenge.id}/run",
        headers=admin_headers,
        json={"verified_only": True},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["total_matches"] == 1
    lpu_match = body["matches"][0]
    assert lpu_match["organization_id"] == org_id
    assert "Environmental Engineering" in lpu_match["matched_capabilities"]
    # Missing capabilities are NOT fabricated!
    assert "Waste-to-Energy" in lpu_match["missing_capabilities"]
    assert "Route Optimization" in lpu_match["missing_capabilities"]
    assert lpu_match["capability_match_score"] < 50.0

    # 10. AISHE Outreach Discovery surfaces unregistered U-0380, NOT LPU, and labels clearly
    outreach_resp = client.get(
        f"/api/v1/matching/challenges/{challenge.id}/aishe-outreach",
        headers=admin_headers,
    )
    assert outreach_resp.status_code == 200
    candidates = outreach_resp.json()["candidates"]
    codes = {c["aishe_code"] for c in candidates}
    assert "U-0380" in codes
    assert "U-0379" not in codes
    for c in candidates:
        assert c["is_registered_partner"] is False
        assert c["outreach_label"] == "AISHE Outreach Candidate — Not a Registered Partner"

    # 11. Core profile update on verified org triggers re-review -> PENDING_VERIFICATION
    r = client.patch(
        f"/api/v1/organizations/{org_id}",
        headers=admin_headers,
        json={"areas_of_expertise": ["Environmental Engineering", "Solid Waste Management"]},
    )
    assert r.status_code == 200
    assert r.json()["verified_status"] == "PENDING_VERIFICATION"

    # 12. Suspended & Rejected organizations are excluded from Smart Matching
    client.patch(
        f"/api/v1/organizations/{org_id}/verification",
        headers=admin_headers,
        json={"status": "SUSPENDED", "verification_notes": "Temporary suspension"},
    )
    r_susp = client.post(f"/api/v1/matching/challenges/{challenge.id}/run", headers=admin_headers, json={})
    assert r_susp.status_code == 200
    assert r_susp.json()["total_matches"] == 0

    client.patch(
        f"/api/v1/organizations/{org_id}/verification",
        headers=admin_headers,
        json={"status": "REJECTED", "verification_notes": "Incomplete documentation"},
    )
    r_rej = client.post(f"/api/v1/matching/challenges/{challenge.id}/run", headers=admin_headers, json={})
    assert r_rej.status_code == 200
    assert r_rej.json()["total_matches"] == 0
    assert r_rej.json()["eligibility_diagnostics"]["excluded_rejected_or_suspended"] == 1

    # 13. Audit events recorded
    actions = {ev.action for ev in db_session.query(AuditEvent).all()}
    assert "ORGANIZATION_REGISTERED_FROM_AISHE" in actions
    assert "ORGANIZATION_VERIFICATION_UPDATED" in actions
    assert "ORGANIZATION_UPDATED" in actions
