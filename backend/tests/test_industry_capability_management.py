"""Tests for Industry Capability Management & Smart Matching integration."""

from app.models.models import AuditEvent, InnovationChallenge, Organization


def test_industry_capability_crud_rbac_validation_and_matching(
    client, db_session, admin_headers, citizen_headers, admin_user
):
    # Create an industry partner without initial industry_capability
    r_org = client.post(
        "/api/v1/organizations",
        headers=admin_headers,
        json={
            "name": "CleanWave Robotics Pvt Ltd",
            "org_type": "industry_company",
            "state": "Karnataka",
            "district": "Bengaluru Urban",
            "description": "Civic waste & sensor automation partner",
            "areas_of_expertise": ["Robotics"],
        },
    )
    assert r_org.status_code == 201
    org_id = r_org.json()["id"]

    # Create a university org to verify 422 rejection on industry-capability endpoint
    univ = Organization(
        name="Test Univ",
        org_type="university",
        verified_status="VERIFIED",
        district="Bengaluru Urban",
        state="Karnataka",
    )
    db_session.add(univ)
    db_session.commit()
    db_session.refresh(univ)

    payload = {
        "domains": ["Waste & Environment", "Solid Waste & Air Quality"],
        "tech_stack": ["Route Optimization", "IoT"],
        "mentorship_available": True,
        "funding_available": True,
        "equipment_available": True,
        "api_access_available": True,
        "deployment_support": True,
        "details": {
            "services_capabilities": "Turnkey garbage fleet routing & smart bin telemetry",
            "collaboration_interests": ["Pilot Deployments", "Equipment Sharing"],
        },
    }

    # 1. Unauthenticated (401) and Citizen (403) cannot upsert industry capability
    assert (
        client.put(f"/api/v1/organizations/{org_id}/industry-capability", json=payload).status_code
        == 401
    )
    assert (
        client.put(
            f"/api/v1/organizations/{org_id}/industry-capability",
            headers=citizen_headers,
            json=payload,
        ).status_code
        == 403
    )

    # 2. Missing org (404), university org (422), and invalid payload type (422)
    assert (
        client.put(
            "/api/v1/organizations/999999/industry-capability",
            headers=admin_headers,
            json=payload,
        ).status_code
        == 404
    )
    assert (
        client.put(
            f"/api/v1/organizations/{univ.id}/industry-capability",
            headers=admin_headers,
            json=payload,
        ).status_code
        == 422
    )
    assert (
        client.put(
            f"/api/v1/organizations/{org_id}/industry-capability",
            headers=admin_headers,
            json={"domains": "not-a-list"},
        ).status_code
        == 422
    )

    # 3. Admin creates industry capabilities
    r_create = client.put(
        f"/api/v1/organizations/{org_id}/industry-capability",
        headers=admin_headers,
        json=payload,
    )
    assert r_create.status_code == 200
    assert r_create.json()["domains"] == ["Waste & Environment", "Solid Waste & Air Quality"]
    assert r_create.json()["tech_stack"] == ["Route Optimization", "IoT"]

    # 4. Admin updates existing capabilities and values persist on retrieval
    updated_payload = {
        **payload,
        "tech_stack": ["Route Optimization", "IoT", "Environmental Engineering"],
        "funding_available": False,
    }
    r_upd = client.put(
        f"/api/v1/organizations/{org_id}/industry-capability",
        headers=admin_headers,
        json=updated_payload,
    )
    assert r_upd.status_code == 200
    assert r_upd.json()["funding_available"] is False

    r_get = client.get(f"/api/v1/organizations/{org_id}", headers=admin_headers)
    assert r_get.status_code == 200
    ic = r_get.json()["industry_capability"]
    assert "Environmental Engineering" in ic["tech_stack"]
    assert ic["details"]["services_capabilities"] == "Turnkey garbage fleet routing & smart bin telemetry"

    # 5. Smart Matching uses updated IndustryCapability and keeps missing capabilities explicit
    challenge = InnovationChallenge(
        reference_number="CHG-IND01",
        title="Residential Solid Waste Collection",
        description="Uncollected residential garbage needing route optimization.",
        domain="Waste & Environment",
        district="Bengaluru Urban",
        priority="high",
        created_by_id=admin_user.id,
        status="open",
        required_expertise=["Route Optimization", "Environmental Engineering", "Waste-to-Energy"],
        required_capabilities=["Route Optimization", "Environmental Engineering", "Waste-to-Energy"],
    )
    db_session.add(challenge)
    db_session.commit()
    db_session.refresh(challenge)

    r_match = client.post(
        f"/api/v1/matching/challenges/{challenge.id}/run",
        headers=admin_headers,
        json={"org_types": ["industry_company"]},
    )
    assert r_match.status_code == 200
    matches = r_match.json()["matches"]
    assert len(matches) == 1
    m = matches[0]
    assert m["organization_id"] == org_id
    assert "Route Optimization" in m["matched_capabilities"]
    assert "Environmental Engineering" in m["matched_capabilities"]
    assert "Waste-to-Energy" in m["missing_capabilities"]

    # 6. Audit log recorded
    actions = {ev.action for ev in db_session.query(AuditEvent).all()}
    assert "ORGANIZATION_INDUSTRY_CAPABILITY_UPDATED" in actions
