"""End-to-end tests for Fixora community groups, standalone projects, volunteers, resources, and RBAC."""

from app.models.models import Feedback, Notification


def test_group_lifecycle_permissions_and_verification(
    client, db_session, citizen_user, admin_user, citizen_headers, admin_headers
):
    # 1. Citizen creates a public group -> automatically becomes owner
    res = client.post(
        "/api/v1/groups",
        headers=citizen_headers,
        json={
            "name": "Green Neighbourhood Collective",
            "category": "environmental",
            "location": "Bengaluru",
            "visibility": "public",
            "description": "Local volunteers planting trees and cleaning parks.",
        },
    )
    assert res.status_code == 201
    group = res.json()
    assert group["slug"] == "green-neighbourhood-collective"
    assert group["verification_status"] == "unverified"
    assert group["member_count"] == 1

    # 2. Duplicate join by owner -> 409
    dup = client.post(f"/api/v1/groups/{group['id']}/join", headers=citizen_headers)
    assert dup.status_code == 409

    # 3. Another user registers and joins public group
    reg = client.post(
        "/api/v1/auth/register",
        json={"name": "Second Member", "email": "member2@example.com", "password": "Password123!"},
    )
    assert reg.status_code == 201
    m2_headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    m2_id = reg.json()["user"]["id"]

    join_res = client.post(f"/api/v1/groups/{group['id']}/join", headers=m2_headers)
    assert join_res.status_code == 200
    assert join_res.json()["status"] == "active"

    # 4. Ordinary member cannot delete group -> 403
    del_forbidden = client.delete(f"/api/v1/groups/{group['id']}", headers=m2_headers)
    assert del_forbidden.status_code == 403

    # 5. Owner submits verification request; ordinary user cannot review -> 403; platform admin approves -> 200
    vreq = client.post(
        f"/api/v1/groups/{group['id']}/verification-request",
        headers=citizen_headers,
        json={
            "verification_type": "registered_ngo",
            "supporting_info": "Registered environmental nonprofit in Bengaluru since 2022.",
            "legal_registration_ref": "NGO-BLR-2022-991",
        },
    )
    assert vreq.status_code == 201
    req_id = vreq.json()["id"]

    rev_forbidden = client.post(
        f"/api/v1/groups/admin/verification-requests/{req_id}/review",
        headers=citizen_headers,
        json={"decision": "approve"},
    )
    assert rev_forbidden.status_code == 403

    rev_ok = client.post(
        f"/api/v1/groups/admin/verification-requests/{req_id}/review",
        headers=admin_headers,
        json={"decision": "approve", "review_notes": "Verified documents."},
    )
    assert rev_ok.status_code == 200
    assert rev_ok.json()["status"] == "approved"

    detail = client.get(f"/api/v1/groups/{group['id']}", headers=m2_headers)
    assert detail.status_code == 200
    assert detail.json()["group"]["verification_status"] == "verified"
    assert detail.json()["group"]["member_count"] == 2
    assert len(detail.json()["members"]) == 2
    assert any(m["user_id"] == m2_id and m["role"] == "member" for m in detail.json()["members"])


def test_standalone_project_issues_volunteers_and_resources(
    client, db_session, citizen_user, citizen_headers
):
    # Create an issue first
    fb = Feedback(
        user_id=citizen_user.id,
        title="Dry lakebed needs desilting and tree cover",
        body="Community volunteers can restore the lake perimeter.",
        location="Ward 12",
        is_public=True,
        status="under_review",
        severity="high",
    )
    db_session.add(fb)
    db_session.commit()
    db_session.refresh(fb)

    # 1. Individual user starts a standalone community project linked to the issue
    proj_res = client.post(
        "/api/v1/projects/community",
        headers=citizen_headers,
        json={
            "title": "Lakebed Restoration Drive",
            "description": "Plant 100 native saplings and clear plastic waste.",
            "category": "Environment",
            "location": "Ward 12",
            "requires_approval": True,
            "required_volunteers": 25,
            "required_skills": ["gardening", "logistics"],
            "issue_ids": [fb.id],
        },
    )
    assert proj_res.status_code == 201
    proj = proj_res.json()
    assert proj["owner_user_id"] == citizen_user.id

    # Linking an issue must NOT auto-close it
    db_session.refresh(fb)
    assert fb.status == "under_review"

    # 2. Second user follows the issue and applies to volunteer
    reg = client.post(
        "/api/v1/auth/register",
        json={"name": "Volunteer Priya", "email": "priya@example.com", "password": "Password123!"},
    )
    assert reg.status_code == 201
    v_headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    v_id = reg.json()["user"]["id"]

    follow = client.post(f"/api/v1/feedback/{fb.id}/follow", headers=v_headers)
    assert follow.status_code == 201
    dup_follow = client.post(f"/api/v1/feedback/{fb.id}/follow", headers=v_headers)
    assert dup_follow.status_code == 409

    app_res = client.post(
        f"/api/v1/projects/{proj['id']}/volunteer",
        headers=v_headers,
        json={"message": "Happy to help on weekends", "skills_offered": ["gardening"]},
    )
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "pending"
    app_id = app_res.json()["id"]

    # Volunteer cannot accept their own application -> 403
    self_accept = client.post(
        f"/api/v1/projects/{proj['id']}/volunteer/{app_id}/review",
        headers=v_headers,
        json={"decision": "accept"},
    )
    assert self_accept.status_code == 403

    # Project owner accepts volunteer -> becomes ProjectMember + notification
    accept_res = client.post(
        f"/api/v1/projects/{proj['id']}/volunteer/{app_id}/review",
        headers=citizen_headers,
        json={"decision": "accept", "assigned_responsibility": "Sapling Coordinator"},
    )
    assert accept_res.status_code == 200
    assert accept_res.json()["status"] == "accepted"

    # 3. Resource requirement & contribution (pledged != fulfilled until confirmed)
    req_res = client.post(
        f"/api/v1/projects/{proj['id']}/resources",
        headers=citizen_headers,
        json={"resource_type": "materials", "name": "Native Saplings", "quantity_needed": 100, "unit": "saplings"},
    )
    assert req_res.status_code == 201
    req_id = req_res.json()["id"]

    pledge = client.post(
        f"/api/v1/projects/{proj['id']}/resources/{req_id}/contribute",
        headers=v_headers,
        json={"quantity": 20, "notes": "Bringing 20 neem saplings"},
    )
    assert pledge.status_code == 201
    assert pledge.json()["status"] == "pledged"
    contrib_id = pledge.json()["id"]

    ws_before = client.get(f"/api/v1/projects/{proj['id']}/workspace", headers=v_headers).json()
    assert ws_before["resources"][0]["quantity_fulfilled"] == 0

    confirm = client.patch(
        f"/api/v1/projects/resources/contributions/{contrib_id}",
        headers=citizen_headers,
        json={"status": "confirmed"},
    )
    assert confirm.status_code == 200

    ws_after = client.get(f"/api/v1/projects/{proj['id']}/workspace", headers=v_headers).json()
    assert ws_after["resources"][0]["quantity_fulfilled"] == 20
    assert ws_after["resources"][0]["remaining"] == 80

    # 4. Community profile & home feed
    prof = client.get("/api/v1/profile/community", headers=v_headers)
    assert prof.status_code == 200
    assert len(prof.json()["projects_participated"]) == 1
    assert len(prof.json()["resource_contributions"]) == 1

    home = client.get("/api/v1/community/home", headers=v_headers)
    assert home.status_code == 200
    assert len(home.json()["volunteer_opportunities"]) >= 1
    assert len(home.json()["projects_needing_resources"]) >= 1
    assert db_session.query(Notification).filter(Notification.user_id == v_id).count() >= 1


def test_community_discovery_multi_user_and_privacy(client):
    # Register 3 independent users (no org/university required)
    def reg_user(name: str, email: str) -> dict[str, str]:
        r = client.post(
            "/api/v1/auth/register",
            json={"name": name, "email": email, "password": "Password123!"},
        )
        assert r.status_code == 201
        return {"Authorization": f"Bearer {r.json()['access_token']}"}

    user_a = reg_user("User A", "usera@example.com")
    user_b = reg_user("User B", "userb@example.com")
    user_c = reg_user("User C", "userc@example.com")

    # 1. User A creates a public group and a private group
    pub_res = client.post(
        "/api/v1/groups",
        headers=user_a,
        json={
            "name": "Solar Neighbourhood Watch",
            "category": "local_community",
            "location": "Pune",
            "visibility": "public",
            "description": "Open solar lighting initiative.",
        },
    )
    assert pub_res.status_code == 201
    pub_id = pub_res.json()["id"]

    priv_res = client.post(
        "/api/v1/groups",
        headers=user_a,
        json={
            "name": "Private Core Organizers",
            "category": "interest_based",
            "location": "Pune",
            "visibility": "private",
            "description": "Restricted internal group.",
        },
    )
    assert priv_res.status_code == 201
    priv_id = priv_res.json()["id"]

    # 2. User B (non-member) discovers User A's public group (with search/category/location/pagination)
    disc_b = client.get(
        "/api/v1/groups?search=Solar&category=local_community&location=Pune&page=1&page_size=10",
        headers=user_b,
    )
    assert disc_b.status_code == 200
    ids_b = [g["id"] for g in disc_b.json()]
    assert pub_id in ids_b
    assert priv_id not in ids_b

    # User B views User A's public group detail (sees creator_name, member_count, etc.)
    detail_b = client.get(f"/api/v1/groups/{pub_id}", headers=user_b)
    assert detail_b.status_code == 200
    assert detail_b.json()["group"]["name"] == "Solar Neighbourhood Watch"
    assert detail_b.json()["group"]["creator_name"] == "User A"
    assert detail_b.json()["group"]["member_count"] == 1

    # 3. User B joins the public group directly
    join_b = client.post(f"/api/v1/groups/{pub_id}/join", headers=user_b)
    assert join_b.status_code == 200
    assert join_b.json()["status"] == "active"

    # 4. User C (not a member) also discovers the same public group
    disc_c = client.get("/api/v1/groups", headers=user_c)
    assert disc_c.status_code == 200
    assert pub_id in [g["id"] for g in disc_c.json()]
    assert priv_id not in [g["id"] for g in disc_c.json()]

    # 5. Private group detail is NOT exposed to non-members (403); User B can request access (pending)
    priv_detail_b = client.get(f"/api/v1/groups/{priv_id}", headers=user_b)
    assert priv_detail_b.status_code == 403

    req_priv_b = client.post(f"/api/v1/groups/{priv_id}/join", headers=user_b)
    assert req_priv_b.status_code == 200
    assert req_priv_b.json()["status"] == "pending"

    # Still cannot view private group while pending
    assert client.get(f"/api/v1/groups/{priv_id}", headers=user_b).status_code == 403

    # 6. Unauthorized user (User B) cannot manage User A's group settings or membership
    assert (
        client.patch(
            f"/api/v1/groups/{pub_id}",
            headers=user_b,
            json={"name": "Hijacked Name"},
        ).status_code
        == 403
    )
    assert client.delete(f"/api/v1/groups/{pub_id}", headers=user_b).status_code == 403
    assert (
        client.post(
            f"/api/v1/groups/{priv_id}/members/2/review",
            headers=user_b,
            json={"decision": "approve"},
        ).status_code
        == 403
    )

