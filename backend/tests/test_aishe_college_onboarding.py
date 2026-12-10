"""Tests for AISHE College Partner Onboarding, Verification, and Smart Matching."""

from app.models.aishe import AISHECollege
from app.models.models import AuditEvent, InnovationChallenge


def test_aishe_college_onboarding_rbac_verification_and_matching(
    client, db_session, admin_headers, citizen_headers, admin_user
):
    col = AISHECollege(
        aishe_code="C-10201",
        name="National Institute of Civic Engineering College",
        state="Punjab",
        district="Kapurthala",
        management="Private Unaided",
        college_type="Affiliated College",
        website="https://nice-college.edu.in",
        establishment_year=2008,
        location="Urban",
        parent_relationship_status="MATCHED",
    )
    outreach_col = AISHECollege(
        aishe_code="C-10202",
        name="Unregistered Kapurthala Science College",
        state="Punjab",
        district="Kapurthala",
        management="State Government",
        college_type="Constituent / University College",
        parent_relationship_status="NEEDS_REVIEW",
    )
    db_session.add_all([col, outreach_col])
    db_session.flush()

    challenge = InnovationChallenge(
        reference_number="CHG-COL01",
        title="Kapurthala Drainage & Water Sensor Pilot",
        description="Urban drainage and drinking water sensor monitoring in Kapurthala.",
        domain="Water & Sanitation",
        district="Kapurthala",
        priority="high",
        created_by_id=admin_user.id,
        status="open",
        required_expertise=["IoT Water Sensors", "Drone Thermal Imaging"],
        required_capabilities=["IoT Water Sensors", "Drone Thermal Imaging"],
    )
    db_session.add(challenge)
    db_session.commit()

    # 1. Unauthorized (401) and Citizen (403) cannot register AISHE college
    assert (
        client.post(f"/api/v1/organizations/from-aishe-college/{col.id}", json={}).status_code
        == 401
    )
    assert (
        client.post(
            f"/api/v1/organizations/from-aishe-college/{col.id}",
            headers=citizen_headers,
            json={},
        ).status_code
        == 403
    )

    # 2. Admin registers college from AISHE
    r_reg = client.post(
        f"/api/v1/organizations/from-aishe-college/{col.id}",
        headers=admin_headers,
        json={
            "areas_of_expertise": ["Water & Sanitation", "IoT Water Sensors"],
            "contact_email": "principal@nice-college.edu.in",
        },
    )
    assert r_reg.status_code == 201
    org = r_reg.json()
    org_id = org["id"]
    assert org["name"] == "National Institute of Civic Engineering College"
    assert org["aishe_college_id"] == col.id
    assert org["aishe_university_id"] is None
    assert org["aishe_college"]["aishe_code"] == "C-10201"
    assert org["verified_status"] == "PENDING_VERIFICATION"

    # 3. AISHE college endpoints reflect registration status
    r_col_detail = client.get(f"/api/v1/aishe/colleges/{col.aishe_code}")
    assert r_col_detail.status_code == 200
    assert r_col_detail.json()["registered_organization_id"] == org_id
    assert r_col_detail.json()["registered_verification_status"] == "PENDING_VERIFICATION"

    r_col_list = client.get("/api/v1/aishe/colleges", params={"search": "C-10201"})
    assert r_col_list.status_code == 200
    assert r_col_list.json()["items"][0]["registered_organization_id"] == org_id

    # 4. Duplicate registration prevented (409) & idempotent mode works
    assert (
        client.post(
            f"/api/v1/organizations/from-aishe-college/{col.aishe_code}",
            headers=admin_headers,
            json={},
        ).status_code
        == 409
    )
    r_idem = client.post(
        f"/api/v1/organizations/from-aishe-college/{col.id}",
        headers=admin_headers,
        json={"idempotent": True},
    )
    assert r_idem.status_code == 201
    assert r_idem.json()["id"] == org_id

    # 5. Pending college is excluded when verified_only=True
    r_pend_match = client.post(
        f"/api/v1/matching/challenges/{challenge.id}/run",
        headers=admin_headers,
        json={"verified_only": True},
    )
    assert r_pend_match.status_code == 200
    assert r_pend_match.json()["total_matches"] == 0
    assert r_pend_match.json()["eligibility_diagnostics"]["pending_or_draft_partners"] == 1

    # 6. Admin verifies college -> participates in Smart Matching with genuine capabilities
    r_ver = client.patch(
        f"/api/v1/organizations/{org_id}/verification",
        headers=admin_headers,
        json={"status": "VERIFIED", "verification_notes": "Verified college credentials"},
    )
    assert r_ver.status_code == 200
    assert r_ver.json()["verified_status"] == "VERIFIED"

    r_match = client.post(
        f"/api/v1/matching/challenges/{challenge.id}/run",
        headers=admin_headers,
        json={"verified_only": True},
    )
    assert r_match.status_code == 200
    assert r_match.json()["total_matches"] == 1
    m = r_match.json()["matches"][0]
    assert m["organization_id"] == org_id
    assert m["aishe_linked"] is True
    assert "IoT Water Sensors" in m["matched_capabilities"]
    assert "Drone Thermal Imaging" in m["missing_capabilities"]

    # Unregistered C-10202 appears in outreach, C-10201 does not
    outreach_codes = {o["aishe_code"] for o in r_match.json()["aishe_outreach"]}
    assert "C-10202" in outreach_codes
    assert "C-10201" not in outreach_codes

    # 7. Admin rejects college -> excluded from Smart Matching
    r_rej = client.patch(
        f"/api/v1/organizations/{org_id}/verification",
        headers=admin_headers,
        json={"status": "REJECTED", "verification_notes": "Rejected during audit"},
    )
    assert r_rej.status_code == 200
    r_after_rej = client.post(
        f"/api/v1/matching/challenges/{challenge.id}/run",
        headers=admin_headers,
        json={},
    )
    assert r_after_rej.status_code == 200
    assert r_after_rej.json()["total_matches"] == 0

    # 8. Audit trail recorded
    actions = {ev.action for ev in db_session.query(AuditEvent).all()}
    assert "ORGANIZATION_REGISTERED_FROM_AISHE_COLLEGE" in actions
    assert "ORGANIZATION_VERIFICATION_UPDATED" in actions
