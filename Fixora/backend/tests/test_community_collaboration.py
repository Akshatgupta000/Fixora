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


def test_end_to_end_issue_to_impact_lifecycle(client, db_session, citizen_user, citizen_headers):
    # 1. Create a public community issue
    fb = Feedback(
        user_id=citizen_user.id,
        title="Broken footbridge over stormwater drain",
        body="Needs wooden planks and railings for school children.",
        location="Ward 7",
        is_public=True,
        status="under_review",
        severity="high",
    )
    db_session.add(fb)
    db_session.commit()
    db_session.refresh(fb)

    # 2. Second user follows the issue & checks community context
    reg = client.post(
        "/api/v1/auth/register",
        json={"name": "Builder Raj", "email": "raj@example.com", "password": "Password123!"},
    )
    assert reg.status_code == 201
    raj_headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    raj_id = reg.json()["user"]["id"]

    assert client.post(f"/api/v1/feedback/{fb.id}/follow", headers=raj_headers).status_code == 201

    # 3. Convert issue into a community project (must NOT auto-resolve issue)
    proj = client.post(
        "/api/v1/projects/community",
        headers=citizen_headers,
        json={
            "title": "Ward 7 Footbridge Repair",
            "category": "Roads & Infrastructure",
            "location": "Ward 7",
            "requires_approval": True,
            "required_volunteers": 5,
            "issue_ids": [fb.id],
        },
    )
    assert proj.status_code == 201
    proj_id = proj.json()["id"]

    db_session.refresh(fb)
    assert fb.status == "under_review"

    issue_ctx = client.get(f"/api/v1/feedback/{fb.id}/community", headers=raj_headers)
    assert issue_ctx.status_code == 200
    assert issue_ctx.json()["is_following"] is True
    assert issue_ctx.json()["followers_count"] == 1
    assert any(p["id"] == proj_id for p in issue_ctx.json()["related_projects"])

    # 4. Volunteer applies, gets accepted, task created & marked done, update published
    app_r = client.post(
        f"/api/v1/projects/{proj_id}/volunteer",
        headers=raj_headers,
        json={"message": "Carpentry skills"},
    )
    assert app_r.status_code == 200
    app_id = app_r.json()["id"]
    assert (
        client.post(
            f"/api/v1/projects/{proj_id}/volunteer/{app_id}/review",
            headers=citizen_headers,
            json={"decision": "accept"},
        ).status_code
        == 200
    )

    task_r = client.post(
        f"/api/v1/projects/{proj_id}/tasks",
        headers=citizen_headers,
        json={"title": "Install timber planks"},
    )
    assert task_r.status_code == 201
    assert (
        client.patch(
            f"/api/v1/projects/tasks/{task_r.json()['id']}",
            headers=citizen_headers,
            json={"status": "done"},
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/v1/projects/{proj_id}/updates",
            headers=citizen_headers,
            json={"title": "Bridge planks installed", "body": "Safe crossing restored."},
        ).status_code
        == 201
    )

    # 5. Resource requirement -> pledged (unverified) -> confirmed
    req_r = client.post(
        f"/api/v1/projects/{proj_id}/resources",
        headers=citizen_headers,
        json={"resource_type": "materials", "name": "Timber planks", "quantity_needed": 10, "unit": "planks"},
    )
    req_id = req_r.json()["id"]
    pledge_r = client.post(
        f"/api/v1/projects/{proj_id}/resources/{req_id}/contribute",
        headers=raj_headers,
        json={"quantity": 4},
    )
    contrib_id = pledge_r.json()["id"]

    ws_pledged = client.get(f"/api/v1/projects/{proj_id}/workspace", headers=raj_headers).json()
    assert ws_pledged["resources"][0]["quantity_pledged"] == 4
    assert ws_pledged["resources"][0]["quantity_fulfilled"] == 0
    assert ws_pledged["resources"][0]["remaining"] == 10

    assert (
        client.patch(
            f"/api/v1/projects/resources/contributions/{contrib_id}",
            headers=citizen_headers,
            json={"status": "confirmed"},
        ).status_code
        == 200
    )

    # 6. Publish completion & impact report (non-admin cannot forge VERIFIED stage)
    imp_r = client.post(
        f"/api/v1/projects/{proj_id}/impact-report",
        headers=citizen_headers,
        json={
            "beneficiaries": 120,
            "volunteer_hours": 18,
            "activities_performed": "Replaced broken planks and added side rails.",
            "lessons_learned": "Pre-treat timber before monsoon.",
            "measurement_stage": "VERIFIED",  # Should downgrade to SELF_REPORTED
            "mark_completed": True,
        },
    )
    assert imp_r.status_code == 201
    assert imp_r.json()["measurement_stage"] == "SELF_REPORTED"

    ws_final = client.get(f"/api/v1/projects/{proj_id}/workspace", headers=raj_headers).json()
    assert ws_final["project"]["status"] == "completed"
    assert ws_final["project"]["progress_pct"] == 100
    assert len(ws_final["impact_assessments"]) == 1
    assert ws_final["resources"][0]["quantity_pledged"] == 0
    assert ws_final["resources"][0]["quantity_fulfilled"] == 4
    assert ws_final["resources"][0]["remaining"] == 6

    # 7. Notifications delivered to Raj
    unread = client.get("/api/v1/notifications/unread-count", headers=raj_headers)
    assert unread.status_code == 200
    assert unread.json()["unread_count"] >= 3
    assert db_session.query(Notification).filter(Notification.user_id == raj_id).count() >= 3


def test_group_collaboration_project_discussions_and_admin_verification_listing(
    client, db_session, admin_user, admin_headers
):
    def _auth(email: str, name: str) -> dict:
        r = client.post(
            "/api/v1/auth/register",
            json={"name": name, "email": email, "password": "Password123!"},
        )
        assert r.status_code == 201
        login = client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "Password123!"},
        )
        assert login.status_code == 200
        return {"Authorization": f"Bearer {login.json()['access_token']}"}

    owner_headers = _auth("collab_owner@example.com", "Collab Owner")
    partner_headers = _auth("collab_partner@example.com", "Collab Partner")
    outsider_headers = _auth("collab_outsider@example.com", "Collab Outsider")

    # Partner creates a group and requests verification
    grp_resp = client.post(
        "/api/v1/groups",
        headers=partner_headers,
        json={
            "name": "Green Hands Alliance",
            "category": "environmental",
            "location": "North Sector",
            "description": "Local tree-planting and cleanup group",
            "visibility": "public",
        },
    )
    assert grp_resp.status_code == 201
    partner_group_id = grp_resp.json()["id"]

    ver_req = client.post(
        f"/api/v1/groups/{partner_group_id}/verification-request",
        headers=partner_headers,
        json={
            "verification_type": "registered_ngo",
            "supporting_info": "Registered environmental nonprofit since 2022.",
            "legal_registration_ref": "Reg #NG-402",
        },
    )
    assert ver_req.status_code == 201

    # Citizen cannot view admin verification requests
    assert client.get("/api/v1/groups/admin/verification-requests", headers=partner_headers).status_code == 403

    # Admin sees enriched verification request with group_name and requester_name
    ver_list = client.get(
        "/api/v1/groups/admin/verification-requests?status_filter=all",
        headers=admin_headers,
    )
    assert ver_list.status_code == 200
    items = ver_list.json()
    matched = [i for i in items if i["group_id"] == partner_group_id]
    assert len(matched) == 1
    assert matched[0]["group_name"] == "Green Hands Alliance"
    assert matched[0]["requester_name"] == "Collab Partner"

    # Owner creates a public project and invites partner's group
    proj_resp = client.post(
        "/api/v1/projects/community",
        headers=owner_headers,
        json={
            "title": "Riverbank Restoration",
            "description": "Clean and replant the riverbank",
            "category": "Environment",
            "location": "North Sector",
            "visibility": "public",
        },
    )
    assert proj_resp.status_code == 201
    project_id = proj_resp.json()["id"]

    invite = client.post(
        f"/api/v1/projects/{project_id}/group-collaborations",
        headers=owner_headers,
        json={"group_id": partner_group_id, "role_description": "Supply 50 saplings"},
    )
    assert invite.status_code == 201
    collab_id = invite.json()["id"]

    # Partner workspace sees can_respond=True; outsider cannot respond
    partner_ws = client.get(f"/api/v1/projects/{project_id}/workspace", headers=partner_headers)
    assert partner_ws.status_code == 200
    collabs = partner_ws.json()["group_collaborations"]
    assert len(collabs) == 1
    assert collabs[0]["can_respond"] is True
    assert collabs[0]["role_description"] == "Supply 50 saplings"

    bad_respond = client.post(
        f"/api/v1/projects/group-collaborations/{collab_id}/respond",
        headers=outsider_headers,
        json={"decision": "accept"},
    )
    assert bad_respond.status_code == 403

    good_respond = client.post(
        f"/api/v1/projects/group-collaborations/{collab_id}/respond",
        headers=partner_headers,
        json={"decision": "accept"},
    )
    assert good_respond.status_code == 200
    assert good_respond.json()["status"] == "accepted"

    # Project discussion: post, reply, edit, report, delete
    c1 = client.post(
        f"/api/v1/projects/{project_id}/comments",
        headers=owner_headers,
        json={"content": "Welcome everyone to the riverbank kickoff!"},
    )
    assert c1.status_code == 201
    c1_id = c1.json()["id"]

    c2 = client.post(
        f"/api/v1/projects/{project_id}/comments",
        headers=partner_headers,
        json={"content": "We have 50 saplings ready.", "parent_id": c1_id},
    )
    assert c2.status_code == 201
    c2_id = c2.json()["id"]

    # Outsider cannot edit partner's comment
    assert (
        client.patch(
            f"/api/v1/projects/comments/{c2_id}",
            headers=outsider_headers,
            json={"content": "Hacked"},
        ).status_code
        == 403
    )

    # Partner edits own comment
    edit_c2 = client.patch(
        f"/api/v1/projects/comments/{c2_id}",
        headers=partner_headers,
        json={"content": "We have 60 saplings ready."},
    )
    assert edit_c2.status_code == 200
    assert edit_c2.json()["content"] == "We have 60 saplings ready."

    # Outsider reports comment
    rep = client.post(
        f"/api/v1/projects/comments/{c2_id}/report",
        headers=outsider_headers,
        json={"reason": "Needs review"},
    )
    assert rep.status_code == 200
    assert rep.json()["reported"] is True

    # Verify threaded list
    thread = client.get(f"/api/v1/projects/{project_id}/comments", headers=owner_headers)
    assert thread.status_code == 200
    comments = thread.json()
    assert len(comments) == 2
    assert comments[1]["parent_id"] == c1_id
    assert comments[1]["is_flagged"] is True

    # Outsider cannot delete partner's comment; partner can
    assert client.delete(f"/api/v1/projects/comments/{c2_id}", headers=outsider_headers).status_code == 403
    assert client.delete(f"/api/v1/projects/comments/{c2_id}", headers=partner_headers).status_code == 200

    # Private project discussion restriction
    priv_proj = client.post(
        "/api/v1/projects/community",
        headers=owner_headers,
        json={
            "title": "Private Steering Project",
            "description": "Internal coordination",
            "category": "Community Development",
            "visibility": "private",
        },
    )
    assert priv_proj.status_code == 201
    priv_id = priv_proj.json()["id"]

    assert client.get(f"/api/v1/projects/{priv_id}/comments", headers=outsider_headers).status_code == 403
    assert (
        client.post(
            f"/api/v1/projects/{priv_id}/comments",
            headers=outsider_headers,
            json={"content": "Should be blocked"},
        ).status_code
        == 403
    )
    assert client.get(f"/api/v1/projects/{priv_id}/comments", headers=owner_headers).status_code == 200


def test_three_user_cross_account_community_and_project_discovery(client, db_session):
    def _auth(email: str, name: str) -> tuple[dict, int]:
        r = client.post(
            "/api/v1/auth/register",
            json={"name": name, "email": email, "password": "Password123!"},
        )
        assert r.status_code == 201
        login = client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "Password123!"},
        )
        assert login.status_code == 200
        return {"Authorization": f"Bearer {login.json()['access_token']}"}, r.json()["user"]["id"]

    headers_a, uid_a = _auth("user_a@example.com", "User A")
    headers_b, uid_b = _auth("user_b@example.com", "User B")
    headers_c, _uid_c = _auth("user_c@example.com", "User C")

    # 1. User A creates a public group and a private group
    g_pub = client.post(
        "/api/v1/groups",
        headers=headers_a,
        json={
            "name": "Green Volunteers",
            "category": "environmental",
            "location": "Jalandhar",
            "visibility": "public",
            "description": "City greening collective",
        },
    )
    assert g_pub.status_code == 201
    g_pub_id = g_pub.json()["id"]

    g_priv = client.post(
        "/api/v1/groups",
        headers=headers_a,
        json={
            "name": "Private Core",
            "category": "local_community",
            "visibility": "private",
        },
    )
    assert g_priv.status_code == 201
    g_priv_id = g_priv.json()["id"]

    # User B and User C both discover "Green Volunteers", neither sees "Private Core"
    for h in (headers_b, headers_c):
        g_list = client.get("/api/v1/groups", headers=h)
        assert g_list.status_code == 200
        names = [g["name"] for g in g_list.json()]
        assert "Green Volunteers" in names
        assert "Private Core" not in names

    # User B opens public group detail and joins it; User B is blocked from private group detail
    assert client.get(f"/api/v1/groups/{g_pub_id}", headers=headers_b).status_code == 200
    join_b = client.post(f"/api/v1/groups/{g_pub_id}/join", headers=headers_b)
    assert join_b.status_code == 200
    assert join_b.json()["status"] == "active"
    g_detail_b = client.get(f"/api/v1/groups/{g_pub_id}", headers=headers_b)
    assert g_detail_b.status_code == 200
    assert g_detail_b.json()["my_membership"]["status"] == "active"
    assert any(m["user_id"] == uid_b for m in g_detail_b.json()["members"])
    assert client.get(f"/api/v1/groups/{g_priv_id}", headers=headers_b).status_code == 403

    # 2. User A creates an individual public project, a group-owned public project, and a private project
    priv_issue = Feedback(
        user_id=uid_a,
        title="Private Draft Issue",
        body="Confidential note",
        is_public=False,
    )
    db_session.add(priv_issue)
    db_session.commit()
    db_session.refresh(priv_issue)

    p_ind = client.post(
        "/api/v1/projects/community",
        headers=headers_a,
        json={
            "title": "Beach Cleanup",
            "description": "Weekend cleanup drive",
            "category": "Environment",
            "visibility": "public",
            "requires_approval": True,
            "issue_ids": [priv_issue.id],
        },
    )
    assert p_ind.status_code == 201
    p_ind_id = p_ind.json()["id"]

    p_grp = client.post(
        "/api/v1/projects/community",
        headers=headers_a,
        json={
            "title": "Group Tree Plantation",
            "description": "Organized by Green Volunteers",
            "category": "Environment",
            "visibility": "public",
            "owner_group_id": g_pub_id,
        },
    )
    assert p_grp.status_code == 201

    p_priv = client.post(
        "/api/v1/projects/community",
        headers=headers_a,
        json={
            "title": "Hidden Project",
            "description": "Private steering",
            "category": "Community Development",
            "visibility": "private",
        },
    )
    assert p_priv.status_code == 201
    p_priv_id = p_priv.json()["id"]

    # User B and User C discover both public projects, neither sees Hidden Project
    for h in (headers_b, headers_c):
        p_list = client.get("/api/v1/projects/discover?scope=discover", headers=h)
        assert p_list.status_code == 200
        titles = [p["title"] for p in p_list.json()]
        assert "Beach Cleanup" in titles
        assert "Group Tree Plantation" in titles
        assert "Hidden Project" not in titles

    # Private project remains 403 for User B
    assert client.get(f"/api/v1/projects/{p_priv_id}/workspace", headers=headers_b).status_code == 403

    # User B views Beach Cleanup workspace (private linked issue must NOT leak!) and applies to volunteer
    ws_b = client.get(f"/api/v1/projects/{p_ind_id}/workspace", headers=headers_b)
    assert ws_b.status_code == 200
    assert all(i["title"] != "Private Draft Issue" for i in ws_b.json()["linked_issues"])

    vol_b = client.post(
        f"/api/v1/projects/{p_ind_id}/volunteer",
        headers=headers_b,
        json={"message": "Count me in", "skills_offered": ["cleanup"]},
    )
    assert vol_b.status_code == 200
    app_id = vol_b.json()["id"]

    # Before acceptance: Beach Cleanup is NOT in User B's joined scope; IS in User A's mine scope
    assert "Beach Cleanup" not in [
        p["title"] for p in client.get("/api/v1/projects/discover?scope=joined", headers=headers_b).json()
    ]
    assert "Beach Cleanup" in [
        p["title"] for p in client.get("/api/v1/projects/discover?scope=mine", headers=headers_a).json()
    ]

    # User A accepts User B -> now appears in User B's joined scope (still not User B's mine scope)
    acc = client.post(
        f"/api/v1/projects/{p_ind_id}/volunteer/{app_id}/review",
        headers=headers_a,
        json={"decision": "accept"},
    )
    assert acc.status_code == 200
    assert "Beach Cleanup" in [
        p["title"] for p in client.get("/api/v1/projects/discover?scope=joined", headers=headers_b).json()
    ]
    assert "Beach Cleanup" not in [
        p["title"] for p in client.get("/api/v1/projects/discover?scope=mine", headers=headers_b).json()
    ]


def test_legacy_projects_endpoint_auth_and_private_visibility(client, db_session):
    from app.models.community import ProjectMember

    def _auth(email: str, name: str) -> tuple[dict, int]:
        r = client.post(
            "/api/v1/auth/register",
            json={"name": name, "email": email, "password": "Password123!"},
        )
        assert r.status_code == 201
        login = client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "Password123!"},
        )
        assert login.status_code == 200
        return {"Authorization": f"Bearer {login.json()['access_token']}"}, r.json()["user"]["id"]

    headers_a, _uid_a = _auth("leg_a@example.com", "Leg A")
    headers_b, uid_b = _auth("leg_b@example.com", "Leg B")
    headers_c, _uid_c = _auth("leg_c@example.com", "Leg C")

    pub_p = client.post(
        "/api/v1/projects/community",
        headers=headers_a,
        json={"title": "Legacy Public Project", "visibility": "public"},
    )
    assert pub_p.status_code == 201
    pub_id = pub_p.json()["id"]

    priv_p = client.post(
        "/api/v1/projects/community",
        headers=headers_a,
        json={"title": "Legacy Private Project", "visibility": "private"},
    )
    assert priv_p.status_code == 201
    priv_id = priv_p.json()["id"]

    # 1. Unauthenticated rejected (clear login cookie set by _auth helper)
    client.cookies.clear()
    assert client.get("/api/v1/projects").status_code == 401
    assert client.get(f"/api/v1/projects/{pub_id}").status_code == 401

    # 2. User B and C see public project, NOT private project
    for h in (headers_b, headers_c):
        res_list = client.get("/api/v1/projects", headers=h)
        assert res_list.status_code == 200
        titles = [p["title"] for p in res_list.json()]
        assert "Legacy Public Project" in titles
        assert "Legacy Private Project" not in titles
        assert client.get(f"/api/v1/projects/{pub_id}", headers=h).status_code == 200
        assert client.get(f"/api/v1/projects/{priv_id}", headers=h).status_code == 403

    # 3. Owner (User A) can access private project
    assert client.get(f"/api/v1/projects/{priv_id}", headers=headers_a).status_code == 200

    # 4. Authorized member (User B) can access private project; User C still blocked
    db_session.add(ProjectMember(project_id=priv_id, user_id=uid_b, role="volunteer"))
    db_session.commit()
    assert client.get(f"/api/v1/projects/{priv_id}", headers=headers_b).status_code == 200
    assert client.get(f"/api/v1/projects/{priv_id}", headers=headers_c).status_code == 403



