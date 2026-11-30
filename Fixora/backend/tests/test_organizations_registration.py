"""Tests for organization-specific partner registration across all 4 partner types."""

from app.models.aishe import AISHEUniversity


def _seed_aishe_uni(db_session):
    uni = AISHEUniversity(
        aishe_code="U-0496",
        name="Aligarh Muslim University, Aligarh",
        state="Uttar Pradesh",
        district="Aligarh",
        website="https://www.amu.ac.in/",
        establishment_year=1875,
        location="Urban",
        university_type="Central University",
    )
    db_session.add(uni)
    db_session.commit()
    db_session.refresh(uni)
    return uni


def test_register_university_with_aishe_and_nested_resources(
    client, db_session, admin_headers
):
    uni = _seed_aishe_uni(db_session)

    res = client.post(
        "/api/v1/organizations",
        headers=admin_headers,
        json={
            "name": "Aligarh Muslim University, Aligarh",
            "org_type": "university",
            "aishe_code": "u-0496",
            "city": "Aligarh",
            "description": "Public central university civic R&D partner",
            "areas_of_expertise": ["Water Quality", "Civil Engineering"],
            "departments": [
                {
                    "name": "Civil Engineering",
                    "code": "CE",
                    "head_of_department": "Prof. A. Khan",
                }
            ],
            "faculty_profiles": [
                {
                    "name": "Dr. S. Verma",
                    "designation": "Associate Professor",
                    "expertise_areas": ["Hydrology", "GIS"],
                }
            ],
            "laboratories": [
                {
                    "name": "Environmental Testing Lab",
                    "code": "ETL-01",
                    "capabilities": ["Water Spectroscopy", "Soil Testing"],
                }
            ],
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["verified_status"] == "verified"
    assert data["aishe_university_id"] == uni.id
    assert data["aishe_university"]["aishe_code"] == "U-0496"
    # Prefilled from AISHEUniversity because state/district/website were omitted
    assert data["state"] == "Uttar Pradesh"
    assert data["district"] == "Aligarh"
    assert data["website"] == "https://www.amu.ac.in/"
    assert data["address"] == "Aligarh"
    assert len(data["departments"]) == 1
    assert len(data["faculty_profiles"]) == 1
    assert len(data["laboratories"]) == 1


def test_register_industry_company(client, citizen_headers):
    res = client.post(
        "/api/v1/organizations",
        headers=citizen_headers,
        json={
            "name": "AquaSense Engineering Pvt Ltd",
            "org_type": "industry_company",
            "state": "Maharashtra",
            "district": "Pune",
            "city": "Pune",
            "description": "Industrial IoT water telemetry provider",
            "areas_of_expertise": ["SCADA", "Water Telemetry"],
            "industry_capability": {
                "domains": ["CleanTech", "Water Management"],
                "tech_stack": ["LoRaWAN", "SCADA"],
                "mentorship_available": True,
                "equipment_available": True,
                "deployment_support": True,
                "details": {
                    "industry_sector": "CleanTech, Water Management",
                    "services_capabilities": "Turnkey sensor network deployment",
                    "collaboration_interests": ["Pilot Deployments", "Co-R&D"],
                },
            },
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["verified_status"] == "pending"
    assert data["org_type"] == "industry_company"
    assert data["address"] == "Pune"
    assert data["industry_capability"]["domains"] == ["CleanTech", "Water Management"]
    assert data["industry_capability"]["details"]["services_capabilities"] == "Turnkey sensor network deployment"


def test_register_startup(client, citizen_headers):
    res = client.post(
        "/api/v1/organizations",
        headers=citizen_headers,
        json={
            "name": "CivicPulse AI",
            "org_type": "startup",
            "state": "Karnataka",
            "district": "Bengaluru Urban",
            "city": "Bengaluru",
            "description": "AI-based road defect detection startup",
            "areas_of_expertise": ["Computer Vision", "Edge AI"],
            "industry_capability": {
                "domains": ["GovTech", "Urban Mobility"],
                "tech_stack": ["Edge AI Cameras", "YOLOv8"],
                "mentorship_available": False,
                "deployment_support": True,
                "details": {
                    "industry_domain": "GovTech, Urban Mobility",
                    "startup_stage": "Seed",
                    "collaboration_interests": ["Civic Pilots"],
                },
            },
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["org_type"] == "startup"
    assert data["industry_capability"]["details"]["startup_stage"] == "Seed"
    assert data["industry_capability"]["tech_stack"] == ["Edge AI Cameras", "YOLOv8"]


def test_register_csr_organization(client, admin_headers):
    res = client.post(
        "/api/v1/organizations",
        headers=admin_headers,
        json={
            "name": "Sahayog CSR Foundation",
            "org_type": "csr_org",
            "state": "Gujarat",
            "district": "Ahmedabad",
            "city": "Ahmedabad",
            "description": "Philanthropic foundation supporting municipal sanitation",
            "areas_of_expertise": ["Rural Sanitation", "Public Health"],
            "industry_capability": {
                "domains": ["Rural Sanitation", "Public Health"],
                "tech_stack": [],
                "mentorship_available": False,
                "funding_available": True,
                "deployment_support": True,
                "details": {
                    "csr_focus_areas": ["Rural Sanitation", "Public Health"],
                    "funding_support_capabilities": "Grants up to 25L INR",
                    "collaboration_interests": ["District Water Projects"],
                },
            },
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["org_type"] == "csr_org"
    assert data["industry_capability"]["funding_available"] is True
    assert data["industry_capability"]["details"]["funding_support_capabilities"] == "Grants up to 25L INR"


def test_organization_registration_validation_and_auth(
    client, db_session, citizen_headers
):
    _seed_aishe_uni(db_session)

    # 1. Unauthenticated -> 401
    unauth = client.post(
        "/api/v1/organizations",
        json={"name": "No Auth Org", "org_type": "startup", "state": "Delhi", "district": "New Delhi"},
    )
    assert unauth.status_code == 401

    # 2. Blank name / state -> 422
    blank_name = client.post(
        "/api/v1/organizations",
        headers=citizen_headers,
        json={"name": "   ", "org_type": "startup", "state": "Delhi", "district": "New Delhi"},
    )
    assert blank_name.status_code == 422

    # 3. Invalid AISHE code -> 404
    bad_aishe = client.post(
        "/api/v1/organizations",
        headers=citizen_headers,
        json={"name": "Unknown Uni", "org_type": "university", "aishe_code": "U-999999"},
    )
    assert bad_aishe.status_code == 404

    # 4. Non-university linking AISHE -> 422
    wrong_link = client.post(
        "/api/v1/organizations",
        headers=citizen_headers,
        json={"name": "Bad Industry", "org_type": "industry_company", "aishe_code": "U-0496"},
    )
    assert wrong_link.status_code == 422

    # 5. Non-university with departments -> 422
    wrong_depts = client.post(
        "/api/v1/organizations",
        headers=citizen_headers,
        json={
            "name": "Bad Startup",
            "org_type": "startup",
            "departments": [{"name": "CS", "code": "CS"}],
        },
    )
    assert wrong_depts.status_code == 422
