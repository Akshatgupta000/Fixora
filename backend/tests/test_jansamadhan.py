def test_priority_scoring_and_override(client, citizen_headers, admin_headers):
    # Create feedback with high severity, population, public safety, daily recurrence
    resp = client.post(
        "/api/v1/feedback",
        headers=citizen_headers,
        json={
            "title": "Water main burst on Elm Road",
            "body": "Major water pipe burst flooding the road and affecting hundreds of homes.",
            "location": "Downtown",
            "district": "Downtown",
            "domain": "Water Supply",
            "feedback_type": "problem",
            "is_public": True,
            "severity": "critical",
            "estimated_affected_population": 600,
            "public_safety_concern": True,
            "recurrence": "recurring_daily",
        },
    )
    assert resp.status_code == 201
    fb = resp.json()
    fb_id = fb["id"]

    # Priority assessment should be auto-computed with 5 factors
    pa = fb["priority_assessment"]
    assert pa is not None
    assert len(pa["factor_breakdown"]) == 5
    assert pa["priority_score"] > 70
    assert pa["recommended_priority"] in ("high", "critical")

    # Citizen cannot override priority
    bad_override = client.post(
        f"/api/v1/feedback/{fb_id}/priority/override",
        headers=citizen_headers,
        json={"final_priority": "low", "reason": "Unauthorized attempt"},
    )
    assert bad_override.status_code == 403

    # Officer/Admin can override priority with reason -> creates audit & notification
    override = client.post(
        f"/api/v1/feedback/{fb_id}/priority/override",
        headers=admin_headers,
        json={"final_priority": "critical", "reason": "Confirmed active hazard by field unit"},
    )
    assert override.status_code == 200
    assert override.json()["final_priority"] == "critical"

    # Citizen receives notification
    notifs = client.get("/api/v1/notifications", headers=citizen_headers)
    assert notifs.status_code == 200
    assert len(notifs.json()) >= 1

    # Admin sees audit log
    audit = client.get("/api/v1/audit?resource_type=Feedback", headers=admin_headers)
    assert audit.status_code == 200
    assert any(e["action"] == "PRIORITY_OVERRIDE" for e in audit.json())


def test_duplicate_detection_clustering_and_split(client, citizen_headers, admin_headers):
    fb1 = client.post(
        "/api/v1/feedback",
        headers=citizen_headers,
        json={
            "title": "Potholes on Market Street",
            "body": "Large potholes on Market Street near the bus stand are damaging vehicles.",
            "location": "Market",
            "district": "Downtown",
            "domain": "Public Works",
            "feedback_type": "complaint",
            "is_public": True,
            "estimated_affected_population": 200,
        },
    ).json()

    fb2 = client.post(
        "/api/v1/feedback",
        headers=citizen_headers,
        json={
            "title": "Deep potholes at Market Street bus stand",
            "body": "Vehicles are getting damaged by deep potholes on Market Street near the bus stand.",
            "location": "Market",
            "district": "Downtown",
            "domain": "Public Works",
            "feedback_type": "complaint",
            "is_public": True,
            "estimated_affected_population": 100,
        },
    ).json()

    # Explainable similar feedback
    sim = client.get(f"/api/v1/feedback/{fb2['id']}/similar")
    assert sim.status_code == 200
    assert len(sim.json()["similar"]) >= 1
    assert "reasons" in sim.json()["similar"][0]

    # Auto-cluster
    cl_resp = client.post("/api/v1/clusters/auto-cluster?similarity_threshold=0.2", headers=admin_headers)
    assert cl_resp.status_code == 200
    clusters = cl_resp.json()
    assert len(clusters) >= 1
    cluster = clusters[0]
    assert cluster["raw_total_population"] == 300
    # Max(200) + 0.7 * 100 = 270
    assert cluster["deduplicated_population"] == 270

    # Split cluster
    split_resp = client.post(
        f"/api/v1/clusters/{cluster['id']}/split",
        headers=admin_headers,
        json={"feedback_ids": [fb2["id"]], "new_name": "Market Bus Stand Sub-Cluster"},
    )
    assert split_resp.status_code == 200
    assert split_resp.json()["new_cluster"]["name"] == "Market Bus Stand Sub-Cluster"


def test_innovation_ecosystem_matching_irl_and_impact(client, citizen_headers, admin_headers):
    # 1. Seed sample university & industry orgs
    seed = client.post("/api/v1/organizations/seed-examples", headers=admin_headers)
    assert seed.status_code == 200

    # 2. Create challenge
    chg = client.post(
        "/api/v1/challenges",
        headers=admin_headers,
        json={
            "title": "Smart Streetlight & Water Sensor Network",
            "description": "Design low-cost IoT monitoring for urban street lighting and water leaks.",
            "domain": "Public Works",
            "district": "Downtown",
            "priority": "high",
            "required_expertise": ["Public Works", "Street Lighting", "IoT"],
            "estimated_beneficiaries": 1000,
        },
    )
    assert chg.status_code == 201
    chg_id = chg.json()["id"]

    # 3. Explainable University & Industry matching
    u_match = client.post(f"/api/v1/challenges/{chg_id}/match-universities", headers=admin_headers)
    assert u_match.status_code == 200
    assert len(u_match.json()["matches"]) >= 1
    assert "why_recommended" in u_match.json()["matches"][0]
    assert len(u_match.json()["matches"][0]["factor_breakdown"]) == 6

    i_match = client.post(f"/api/v1/challenges/{chg_id}/match-industry", headers=admin_headers)
    assert i_match.status_code == 200
    assert len(i_match.json()["matches"]) >= 1

    # 4. Team & Proposal
    team = client.post(
        "/api/v1/teams",
        headers=citizen_headers,
        json={"name": "Civic Innovators", "challenge_id": chg_id},
    )
    assert team.status_code == 201
    team_id = team.json()["id"]

    prop = client.post(
        "/api/v1/proposals",
        headers=citizen_headers,
        json={
            "challenge_id": chg_id,
            "team_id": team_id,
            "title": "Solar LoRa Streetlight Controller",
            "problem_understanding": "Streetlights fail without automated fault alerts.",
            "proposed_solution": "Deploy LoRaWAN current sensors on streetlights.",
            "technical_approach": "ESP32 + LoRa + FastAPI telemetry dashboard.",
            "implementation_plan": "Phase 1 lab test, Phase 2 Downtown pilot.",
            "expected_beneficiaries": 800,
        },
    )
    assert prop.status_code == 201
    prop_id = prop.json()["id"]

    rev = client.post(
        f"/api/v1/proposals/{prop_id}/review",
        headers=admin_headers,
        json={"decision": "approved", "feedback": "Strong technical plan. Approved for project."},
    )
    assert rev.status_code == 200
    assert rev.json()["status"] == "approved"

    # 5. Project & IRL progression rules
    proj = client.post(
        "/api/v1/projects",
        headers=citizen_headers,
        json={
            "challenge_id": chg_id,
            "proposal_id": prop_id,
            "team_id": team_id,
            "title": "Solar LoRa Streetlight Pilot",
            "department": "Public Works",
        },
    )
    assert proj.status_code == 201
    proj_id = proj.json()["id"]
    assert proj.json()["current_irl"] == "IRL_1"

    # Cannot jump directly from IRL_1 to IRL_3
    bad_jump = client.post(
        f"/api/v1/projects/{proj_id}/irl/advance",
        headers=admin_headers,
        json={"target_irl": "IRL_3", "reason": "Skip ahead"},
    )
    assert bad_jump.status_code == 400

    # Sequential advance IRL_1 -> IRL_2 -> ... -> IRL_5
    for target in ["IRL_2", "IRL_3", "IRL_4", "IRL_5"]:
        ok = client.post(
            f"/api/v1/projects/{proj_id}/irl/advance",
            headers=admin_headers,
            json={"target_irl": target, "reason": f"Completed {target}"},
        )
        assert ok.status_code == 200

    # IRL_6 blocked without a pilot
    no_pilot = client.post(
        f"/api/v1/projects/{proj_id}/irl/advance",
        headers=admin_headers,
        json={"target_irl": "IRL_6", "reason": "Ready for pilot"},
    )
    assert no_pilot.status_code == 400

    # Register pilot -> IRL_6 succeeds
    pilot = client.post(
        f"/api/v1/projects/{proj_id}/pilots",
        headers=citizen_headers,
        json={
            "target_community": "Ward 4 Residents",
            "location": "Market Road",
            "district": "Downtown",
            "objectives": "Test 10 smart streetlights for 30 days",
        },
    )
    assert pilot.status_code == 201
    assert (
        client.post(
            f"/api/v1/projects/{proj_id}/irl/advance",
            headers=admin_headers,
            json={"target_irl": "IRL_6", "reason": "Pilot launched"},
        ).status_code
        == 200
    )

    # Advance to IRL_7, register deployment -> IRL_8
    assert (
        client.post(
            f"/api/v1/projects/{proj_id}/irl/advance",
            headers=admin_headers,
            json={"target_irl": "IRL_7", "reason": "Deployment ready"},
        ).status_code
        == 200
    )
    dep = client.post(
        f"/api/v1/projects/{proj_id}/deployments",
        headers=citizen_headers,
        json={
            "pilot_id": pilot.json()["id"],
            "location": "Downtown Corridor",
            "district": "Downtown",
            "operational_status": "active",
            "estimated_beneficiaries": 800,
        },
    )
    assert dep.status_code == 201
    assert (
        client.post(
            f"/api/v1/projects/{proj_id}/irl/advance",
            headers=admin_headers,
            json={"target_irl": "IRL_8", "reason": "Deployed"},
        ).status_code
        == 200
    )

    # Impact Assessment & Verification -> IRL_9
    ia = client.post(
        f"/api/v1/projects/{proj_id}/impact",
        headers=citizen_headers,
        json={
            "deployment_id": dep.json()["id"],
            "target_population": 800,
            "raw_beneficiaries_count": 750,
            "verified_beneficiaries_count": 720,
            "baseline_value": 100.0,
            "post_deployment_value": 20.0,
            "citizen_satisfaction_avg": 4.5,
            "has_sustainability_plan": True,
            "is_deployment_active": True,
        },
    )
    assert ia.status_code == 201
    assert ia.json()["total_impact_score"] > 80

    ver = client.post(
        f"/api/v1/projects/impact/{ia.json()['id']}/verify",
        headers=admin_headers,
        json={"status": "verified", "verification_notes": "Field audit confirmed 80% outage reduction"},
    )
    assert ver.status_code == 200
    assert (
        client.post(
            f"/api/v1/projects/{proj_id}/irl/advance",
            headers=admin_headers,
            json={"target_irl": "IRL_9", "reason": "Impact verified"},
        ).status_code
        == 200
    )


def test_project_detail_requires_authentication(client, db_session, admin_headers, citizen_headers, admin_user):
    from app.models.models import InnovationChallenge, Project, Team

    ch = InnovationChallenge(
        reference_number="CHG-AUTH01",
        title="Auth Test Challenge",
        description="Test",
        domain="Water",
        district="General",
        priority="medium",
        created_by_id=admin_user.id,
        status="open",
    )
    db_session.add(ch)
    db_session.flush()
    team = Team(name="Auth Test Team", challenge_id=ch.id, created_by_id=admin_user.id)
    db_session.add(team)
    db_session.flush()
    proj = Project(challenge_id=ch.id, team_id=team.id, title="Auth Guarded Project", status="active", current_irl="IRL_1")
    db_session.add(proj)
    db_session.commit()
    db_session.refresh(proj)

    assert client.get(f"/api/v1/projects/{proj.id}").status_code == 401
    assert client.get(f"/api/v1/projects/{proj.id}", headers=citizen_headers).status_code == 200
    assert client.get(f"/api/v1/projects/{proj.id}", headers=admin_headers).status_code == 200

