"""Comprehensive automated tests for Project Lifecycle, IRL-0..IRL-9, Collaborations, Pilots, Deployments & Impact."""

from app.models.models import (
    AuditEvent,
    Collaboration,
    InnovationChallenge,
    Organization,
    Project,
    Team,
)


def _seed_challenge_and_team(db_session, admin_user):
    ch = InnovationChallenge(
        reference_number="CHG-PROJ01",
        title="Smart Drainage Monitoring",
        description="Sensor-based drainage overflow prevention.",
        domain="Water & Sanitation",
        district="Ludhiana",
        priority="high",
        created_by_id=admin_user.id,
        status="open",
    )
    db_session.add(ch)
    db_session.flush()
    team = Team(name="HydroTech Team", challenge_id=ch.id, created_by_id=admin_user.id)
    db_session.add(team)
    db_session.commit()
    db_session.refresh(ch)
    db_session.refresh(team)
    return ch, team


def test_project_crud_workspace_update_and_filtering(client, db_session, admin_headers, citizen_headers, admin_user):
    ch, team = _seed_challenge_and_team(db_session, admin_user)

    # Create project
    r_create = client.post(
        "/api/v1/projects",
        headers=admin_headers,
        json={"challenge_id": ch.id, "team_id": team.id, "title": "Drainage Pilot", "department": "Water"},
    )
    assert r_create.status_code == 201
    proj = r_create.json()
    assert proj["current_irl"] == "IRL_1"
    assert proj["status"] == "active"

    # Audit event recorded
    assert (
        db_session.query(AuditEvent)
        .filter(AuditEvent.action == "PROJECT_CREATED", AuditEvent.resource_id == str(proj["id"]))
        .first()
        is not None
    )

    # List & filter
    assert len(client.get("/api/v1/projects", params={"status_filter": "active"}).json()) == 1
    assert len(client.get("/api/v1/projects", params={"status_filter": "completed"}).json()) == 0

    # Workspace update RBAC & completed_at auto-population
    assert client.patch(f"/api/v1/projects/{proj['id']}", json={"status": "completed"}).status_code == 401
    assert (
        client.patch(f"/api/v1/projects/{proj['id']}", headers=citizen_headers, json={"status": "completed"}).status_code
        == 403
    )

    r_upd = client.patch(
        f"/api/v1/projects/{proj['id']}",
        headers=admin_headers,
        json={"status": "completed", "completion_report": "All deliverables verified."},
    )
    assert r_upd.status_code == 200
    assert r_upd.json()["status"] == "completed"
    db_proj = db_session.query(Project).filter(Project.id == proj["id"]).first()
    assert db_proj is not None and db_proj.completed_at is not None

    # Retrieval & 404
    assert client.get(f"/api/v1/projects/{proj['id']}", headers=admin_headers).status_code == 200
    assert client.get("/api/v1/projects/999999", headers=admin_headers).status_code == 404


def test_irl_definitions_invalid_transitions_and_milestones(
    client, db_session, admin_headers, citizen_headers, admin_user
):
    ch, team = _seed_challenge_and_team(db_session, admin_user)
    proj_id = client.post(
        "/api/v1/projects",
        headers=admin_headers,
        json={"challenge_id": ch.id, "team_id": team.id, "title": "IRL Rules Project"},
    ).json()["id"]

    # IRL-0 through IRL-9 definitions
    defs = client.get("/api/v1/projects/irl-definitions").json()["definitions"]
    assert [d["level"] for d in defs] == [f"IRL_{i}" for i in range(10)]

    # Citizen/anon cannot advance IRL
    assert (
        client.post(f"/api/v1/projects/{proj_id}/irl/advance", json={"target_irl": "IRL_2", "reason": "Test"}).status_code
        == 401
    )
    assert (
        client.post(
            f"/api/v1/projects/{proj_id}/irl/advance",
            headers=citizen_headers,
            json={"target_irl": "IRL_2", "reason": "Test"},
        ).status_code
        == 403
    )

    # Skipping IRL levels (IRL_1 -> IRL_5) or jumping to IRL_9 without verified impact is rejected (400)
    assert (
        client.post(
            f"/api/v1/projects/{proj_id}/irl/advance",
            headers=admin_headers,
            json={"target_irl": "IRL_5", "reason": "Skip test"},
        ).status_code
        == 400
    )
    assert (
        client.post(
            f"/api/v1/projects/{proj_id}/irl/advance",
            headers=admin_headers,
            json={"target_irl": "IRL_9", "reason": "Premature scale"},
        ).status_code
        == 400
    )

    # Milestone creation & RBAC on approval
    ms = client.post(
        f"/api/v1/projects/{proj_id}/milestones",
        headers=citizen_headers,
        json={"title": "Design Spec", "irl_stage": "IRL_2"},
    )
    assert ms.status_code == 201
    ms_id = ms.json()["id"]

    assert (
        client.patch(
            f"/api/v1/projects/milestones/{ms_id}",
            headers=citizen_headers,
            json={"status": "approved", "notes": "Self-approve"},
        ).status_code
        == 403
    )
    r_app = client.patch(
        f"/api/v1/projects/milestones/{ms_id}",
        headers=admin_headers,
        json={"status": "approved", "notes": "Reviewed by admin"},
    )
    assert r_app.status_code == 200
    assert r_app.json()["status"] == "approved"


def test_collaborations_pilots_deployments_and_impact_verification(
    client, db_session, admin_headers, citizen_headers, admin_user
):
    ch, team = _seed_challenge_and_team(db_session, admin_user)
    org = Organization(name="Collab Industry", org_type="industry_company", verified_status="VERIFIED", district="Ludhiana", state="Punjab")
    db_session.add(org)
    db_session.commit()
    db_session.refresh(org)

    proj_id = client.post(
        "/api/v1/projects",
        headers=admin_headers,
        json={"challenge_id": ch.id, "team_id": team.id, "title": "Full Lifecycle Project"},
    ).json()["id"]

    # Collaboration creation & status transition
    r_col = client.post(
        f"/api/v1/projects/{proj_id}/collaborations",
        headers=admin_headers,
        json={"industry_org_id": org.id, "collaboration_type": "equipment", "description": "Sponsoring sensors"},
    )
    assert r_col.status_code == 201
    collab_id = r_col.json()["id"]
    assert r_col.json()["status"] == "proposed"

    r_col_upd = client.patch(
        f"/api/v1/matching/collaborations/{collab_id}/status",
        headers=admin_headers,
        json={"status": "APPROVED", "status_notes": "Partner confirmed"},
    )
    assert r_col_upd.status_code == 200
    assert db_session.query(Collaboration).filter(Collaboration.id == collab_id).first().status == "APPROVED"

    # Pilot & Deployment creation
    r_pil = client.post(
        f"/api/v1/projects/{proj_id}/pilots",
        headers=admin_headers,
        json={"target_community": "Ward 12 Residents", "location": "Ward 12", "objectives": "Deploy 10 water sensors"},
    )
    assert r_pil.status_code == 201

    r_dep = client.post(
        f"/api/v1/projects/{proj_id}/deployments",
        headers=admin_headers,
        json={"location": "Ward 12 Pump Station", "operational_status": "active", "estimated_beneficiaries": 500},
    )
    assert r_dep.status_code == 201

    # Impact assessment & verification RBAC
    r_imp = client.post(
        f"/api/v1/projects/{proj_id}/impact",
        headers=admin_headers,
        json={
            "target_population": 500,
            "verified_beneficiaries_count": 420,
            "raw_beneficiaries_count": 450,
            "baseline_value": 100.0,
            "post_deployment_value": 25.0,
            "citizen_satisfaction_avg": 4.4,
            "sustainability_rating": 4.0,
            "has_sustainability_plan": True,
            "is_deployment_active": True,
        },
    )
    assert r_imp.status_code == 201
    imp_id = r_imp.json()["id"]
    assert r_imp.json()["status"] == "submitted"
    assert r_imp.json()["total_impact_score"] > 0

    assert client.post(f"/api/v1/projects/impact/{imp_id}/verify", json={"status": "verified", "verification_notes": "ok"}).status_code == 401
    assert (
        client.post(
            f"/api/v1/projects/impact/{imp_id}/verify",
            headers=citizen_headers,
            json={"status": "verified", "verification_notes": "ok"},
        ).status_code
        == 403
    )

    r_ver = client.post(
        f"/api/v1/projects/impact/{imp_id}/verify",
        headers=admin_headers,
        json={"status": "verified", "verification_notes": "Field audit passed"},
    )
    assert r_ver.status_code == 200
    assert r_ver.json()["status"] == "verified"

    # Detail endpoint reflects all created lifecycle records
    detail = client.get(f"/api/v1/projects/{proj_id}", headers=admin_headers).json()
    assert len(detail["collaborations"]) == 1
    assert len(detail["pilots"]) == 1
    assert len(detail["deployments"]) == 1
    assert len(detail["impact_assessments"]) == 1
    assert detail["impact_assessments"][0]["status"] == "verified"


def test_project_lifecycle_invalid_ids_and_missing_fields(client, admin_headers):
    assert client.post("/api/v1/projects", headers=admin_headers, json={"title": "Missing FKs"}).status_code == 422
    assert client.post("/api/v1/projects/999999/milestones", headers=admin_headers, json={"title": "M1"}).status_code == 404
    assert client.patch("/api/v1/projects/milestones/999999", headers=admin_headers, json={"status": "approved"}).status_code == 404
    assert (
        client.post(
            "/api/v1/projects/999999/pilots",
            headers=admin_headers,
            json={"target_community": "Ward 1", "location": "Ward 1", "objectives": "Test pilot"},
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/v1/projects/999999/deployments",
            headers=admin_headers,
            json={"location": "Ward 1", "operational_status": "active"},
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/v1/projects/impact/999999/verify",
            headers=admin_headers,
            json={"status": "verified", "verification_notes": "Missing"},
        ).status_code
        == 404
    )
