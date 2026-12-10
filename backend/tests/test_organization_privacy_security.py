"""Security & privacy tests for Organization API endpoints."""

from app.models.aishe import AISHEUniversity


PRIVATE_ORG_FIELDS = {
    "contact_email",
    "contact_phone",
    "verification_notes",
    "verified_by_id",
    "verified_at",
}


def _seed_aishe_and_partner(client, db_session, admin_headers):
    uni = AISHEUniversity(
        aishe_code="U-0777",
        name="Security Test University",
        state="Punjab",
        district="Kapurthala",
        website="https://sec-test.edu.in",
        university_type="State Private University",
        establishment_year=2010,
    )
    db_session.add(uni)
    db_session.commit()
    db_session.refresh(uni)

    res = client.post(
        f"/api/v1/organizations/from-aishe/{uni.id}",
        headers=admin_headers,
        json={
            "contact_email": "private-registrar@sec-test.edu.in",
            "contact_phone": "+91-9876543210",
            "description": "Public research university description",
            "areas_of_expertise": ["Water Quality", "IoT"],
        },
    )
    assert res.status_code == 201
    org_id = res.json()["id"]

    ver = client.patch(
        f"/api/v1/organizations/{org_id}/verification",
        headers=admin_headers,
        json={"status": "VERIFIED", "verification_notes": "Internal admin review note: KYC checked"},
    )
    assert ver.status_code == 200
    return uni, org_id


def test_public_and_citizen_org_responses_exclude_private_fields(
    client, db_session, admin_headers, citizen_headers
):
    uni, org_id = _seed_aishe_and_partner(client, db_session, admin_headers)

    # 1. Unauthenticated GET /organizations & GET /organizations/{id}
    r_pub_list = client.get("/api/v1/organizations")
    assert r_pub_list.status_code == 200
    items = r_pub_list.json()
    assert len(items) == 1
    assert items[0]["name"] == "Security Test University"
    assert items[0]["website"] == "https://sec-test.edu.in"
    assert items[0]["aishe_university"]["aishe_code"] == "U-0777"
    assert PRIVATE_ORG_FIELDS.isdisjoint(items[0].keys())

    r_pub_detail = client.get(f"/api/v1/organizations/{org_id}")
    assert r_pub_detail.status_code == 200
    assert PRIVATE_ORG_FIELDS.isdisjoint(r_pub_detail.json().keys())

    # 2. Authenticated Citizen GET /organizations & GET /organizations/{id}
    r_cit_list = client.get("/api/v1/organizations", headers=citizen_headers)
    assert r_cit_list.status_code == 200
    assert PRIVATE_ORG_FIELDS.isdisjoint(r_cit_list.json()[0].keys())

    r_cit_detail = client.get(f"/api/v1/organizations/{org_id}", headers=citizen_headers)
    assert r_cit_detail.status_code == 200
    assert PRIVATE_ORG_FIELDS.isdisjoint(r_cit_detail.json().keys())

    # 3. Admin GET /organizations & GET /organizations/{id} retain full private/audit fields
    r_adm_list = client.get("/api/v1/organizations", headers=admin_headers)
    assert r_adm_list.status_code == 200
    adm_item = r_adm_list.json()[0]
    assert adm_item["contact_email"] == "private-registrar@sec-test.edu.in"
    assert adm_item["contact_phone"] == "+91-9876543210"
    assert adm_item["verification_notes"] == "Internal admin review note: KYC checked"
    assert adm_item["verified_by_id"] is not None

    r_adm_detail = client.get(f"/api/v1/organizations/{org_id}", headers=admin_headers)
    assert r_adm_detail.status_code == 200
    assert r_adm_detail.json()["contact_email"] == "private-registrar@sec-test.edu.in"


def test_unauthorized_admin_organization_endpoints_rejected(
    client, db_session, admin_headers, citizen_headers
):
    uni, org_id = _seed_aishe_and_partner(client, db_session, admin_headers)

    admin_only_calls = [
        ("POST", f"/api/v1/organizations/from-aishe/{uni.id}", {}),
        ("PATCH", f"/api/v1/organizations/{org_id}", {"website": "https://evil.example"}),
        ("PATCH", f"/api/v1/organizations/{org_id}/verification", {"status": "SUSPENDED"}),
        ("POST", f"/api/v1/organizations/{org_id}/departments", {"name": "CSE", "code": "CSE"}),
    ]
    for method, url, body in admin_only_calls:
        r_anon = client.request(method, url, json=body)
        assert r_anon.status_code == 401
        r_cit = client.request(method, url, headers=citizen_headers, json=body)
        assert r_cit.status_code == 403

    # Duplicate AISHE registration still blocked with 409 for admin
    r_dup = client.post(f"/api/v1/organizations/from-aishe/{uni.id}", headers=admin_headers, json={})
    assert r_dup.status_code == 409
