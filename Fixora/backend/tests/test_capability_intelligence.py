"""Comprehensive automated tests for Capability Intelligence, Verification, CSV Import, Smart Matching & Security."""

from unittest.mock import patch

from sqlalchemy.exc import SQLAlchemyError

from app.models.aishe import AISHECollege, AISHEUniversity, DataImportBatch
from app.models.models import AuditEvent, InnovationChallenge, Organization, UniversityDepartment


def _create_uni(client, admin_headers, name="Test Capability University", district="Kapurthala"):
    r = client.post(
        "/api/v1/organizations",
        headers=admin_headers,
        json={
            "name": name,
            "org_type": "university",
            "state": "Punjab",
            "district": district,
            "areas_of_expertise": ["Water & Sanitation"],
        },
    )
    assert r.status_code == 201
    return r.json()["id"]


# ── Original end-to-end smoke test ──────────────────────────────────────────


def test_capability_edit_archive_verify_csv_import_and_matching(
    client, db_session, admin_headers, citizen_headers, admin_user
):
    org_id = _create_uni(client, admin_headers, "Capability Intelligence University")

    r_dept = client.post(
        f"/api/v1/organizations/{org_id}/departments",
        headers=admin_headers,
        json={"name": "Environmental Engineering", "code": "ENV", "source_url": "https://uni.edu/env"},
    )
    assert r_dept.status_code == 201
    dept_id = r_dept.json()["id"]
    assert r_dept.json()["source_url"] == "https://uni.edu/env"

    r_fac = client.post(
        f"/api/v1/organizations/{org_id}/faculty",
        headers=admin_headers,
        json={"name": "Dr. Meera Singh", "designation": "Professor", "expertise_areas": ["IoT Water Sensors"]},
    )
    assert r_fac.status_code == 201
    fac_id = r_fac.json()["id"]

    r_lab = client.post(
        f"/api/v1/organizations/{org_id}/laboratories",
        headers=admin_headers,
        json={"name": "Hydrology Lab", "code": "HYD", "capabilities": ["Spectroscopy Assay"], "equipment_list": ["Spectrometer"]},
    )
    assert r_lab.status_code == 201
    lab_id = r_lab.json()["id"]

    assert (
        client.patch(
            f"/api/v1/organizations/{org_id}/capabilities/department/{dept_id}/verify",
            headers=citizen_headers,
            json={"status": "VERIFIED"},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/organizations/{org_id}/capabilities/department/{dept_id}/verify",
            json={"status": "VERIFIED"},
        ).status_code
        == 401
    )

    r_ver_dept = client.patch(
        f"/api/v1/organizations/{org_id}/capabilities/department/{dept_id}/verify",
        headers=admin_headers,
        json={"status": "VERIFIED", "verification_notes": "Official department page verified"},
    )
    assert r_ver_dept.status_code == 200
    assert r_ver_dept.json()["verification_status"] == "VERIFIED"

    r_rej_lab = client.patch(
        f"/api/v1/organizations/{org_id}/capabilities/laboratory/{lab_id}/verify",
        headers=admin_headers,
        json={"status": "REJECTED", "verification_notes": "Equipment unconfirmed"},
    )
    assert r_rej_lab.status_code == 200
    assert r_rej_lab.json()["verification_status"] == "REJECTED"

    r_arch = client.patch(
        f"/api/v1/organizations/{org_id}/faculty/{fac_id}",
        headers=admin_headers,
        json={"is_archived": True},
    )
    assert r_arch.status_code == 200
    assert r_arch.json()["is_archived"] is True

    challenge = InnovationChallenge(
        reference_number="CHG-CAP01",
        title="Water Quality & Sensor Pilot",
        description="Monitoring water quality and IoT water sensors.",
        domain="Water & Sanitation",
        district="Kapurthala",
        priority="high",
        created_by_id=admin_user.id,
        status="open",
        required_expertise=["IoT Sensors", "Spectroscopy Assay"],
        required_capabilities=["IoT Sensors", "Spectroscopy Assay"],
    )
    db_session.add(challenge)
    db_session.commit()

    r_match = client.post(
        f"/api/v1/matching/challenges/{challenge.id}/run",
        headers=admin_headers,
        json={},
    )
    assert r_match.status_code == 200
    m = r_match.json()["matches"][0]
    assert "Spectroscopy Assay" in m["missing_capabilities"]
    assert "IoT Sensors" in m["missing_capabilities"]
    assert "1 verified, 0 unverified/pending" in m["why_recommended"]

    csv_payload = (
        "kind,name,code,domains_or_expertise,equipment,source_url\n"
        "department,Environmental Engineering,ENV,Water,,https://uni.edu/env\n"
        "laboratory,Sensor Prototyping Lab,SPL,IoT Water Sensors,Oscilloscope;Flow Meter,https://uni.edu/spl\n"
        "invalid_kind,Bad Row,BAD,,,\n"
    )
    r_prev = client.post(
        f"/api/v1/organizations/{org_id}/capabilities/import-preview",
        headers=admin_headers,
        json={"csv_text": csv_payload},
    )
    assert r_prev.status_code == 200
    prev = r_prev.json()
    assert prev["valid_count"] == 1
    assert prev["duplicate_count"] == 1
    assert prev["error_count"] == 1

    r_comm = client.post(
        f"/api/v1/organizations/{org_id}/capabilities/import-commit",
        headers=admin_headers,
        json={"csv_text": csv_payload},
    )
    assert r_comm.status_code == 201
    comm = r_comm.json()
    assert comm["inserted_count"] == 1
    assert comm["initial_verification_status"] == "PENDING_VERIFICATION"

    assert db_session.query(DataImportBatch).filter(DataImportBatch.id == comm["batch_id"]).first() is not None
    actions = {ev.action for ev in db_session.query(AuditEvent).all()}
    assert "CAPABILITY_VERIFICATION_UPDATED" in actions
    assert "CAPABILITIES_CSV_IMPORTED" in actions


# ── Capability CRUD & Cross-Org Isolation ───────────────────────────────────


def test_capability_crud_create_update_archive_and_retrieve(client, admin_headers):
    org_id = _create_uni(client, admin_headers, "CRUD Uni")

    # Create department, faculty, laboratory
    dept = client.post(
        f"/api/v1/organizations/{org_id}/departments",
        headers=admin_headers,
        json={"name": "Civil Engineering", "code": "CIV", "source_url": "https://uni.edu/civ"},
    )
    assert dept.status_code == 201
    dept_id = dept.json()["id"]

    fac = client.post(
        f"/api/v1/organizations/{org_id}/faculty",
        headers=admin_headers,
        json={"department_id": dept_id, "name": "Dr. Arjun Rao", "designation": "Associate Professor", "expertise_areas": ["Hydrology"]},
    )
    assert fac.status_code == 201
    fac_id = fac.json()["id"]

    lab = client.post(
        f"/api/v1/organizations/{org_id}/laboratories",
        headers=admin_headers,
        json={"department_id": dept_id, "name": "GeoTech Lab", "code": "GEO", "capabilities": ["Soil Testing"], "equipment_list": ["Triaxial Rig"]},
    )
    assert lab.status_code == 201
    lab_id = lab.json()["id"]

    # Update each record
    u_dept = client.patch(
        f"/api/v1/organizations/{org_id}/departments/{dept_id}",
        headers=admin_headers,
        json={"name": "Civil & Water Engineering", "source_url": "https://uni.edu/civ-v2"},
    )
    assert u_dept.status_code == 200
    assert u_dept.json()["name"] == "Civil & Water Engineering"
    assert u_dept.json()["source_url"] == "https://uni.edu/civ-v2"

    u_fac = client.patch(
        f"/api/v1/organizations/{org_id}/faculty/{fac_id}",
        headers=admin_headers,
        json={"designation": "Professor", "expertise_areas": ["Hydrology", "GIS"]},
    )
    assert u_fac.status_code == 200
    assert u_fac.json()["designation"] == "Professor"
    assert "GIS" in u_fac.json()["expertise_areas"]

    u_lab = client.patch(
        f"/api/v1/organizations/{org_id}/laboratories/{lab_id}",
        headers=admin_headers,
        json={"capabilities": ["Soil Testing", "Concrete Testing"]},
    )
    assert u_lab.status_code == 200
    assert "Concrete Testing" in u_lab.json()["capabilities"]

    # Archive each record
    assert client.patch(f"/api/v1/organizations/{org_id}/departments/{dept_id}", headers=admin_headers, json={"is_archived": True}).json()["is_archived"] is True
    assert client.patch(f"/api/v1/organizations/{org_id}/faculty/{fac_id}", headers=admin_headers, json={"is_archived": True}).json()["is_archived"] is True
    assert client.patch(f"/api/v1/organizations/{org_id}/laboratories/{lab_id}", headers=admin_headers, json={"is_archived": True}).json()["is_archived"] is True

    # Default listing excludes archived records
    caps_default = client.get(f"/api/v1/organizations/{org_id}/capabilities", headers=admin_headers).json()
    assert len(caps_default["departments"]) == 0
    assert len(caps_default["faculty_profiles"]) == 0
    assert len(caps_default["laboratories"]) == 0

    # Admin can retrieve archived records with include_archived=true
    caps = client.get(
        f"/api/v1/organizations/{org_id}/capabilities",
        headers=admin_headers,
        params={"include_archived": True},
    ).json()
    assert len(caps["departments"]) == 1 and caps["departments"][0]["is_archived"] is True
    assert len(caps["faculty_profiles"]) == 1 and caps["faculty_profiles"][0]["is_archived"] is True
    assert len(caps["laboratories"]) == 1 and caps["laboratories"][0]["is_archived"] is True


def test_capability_cross_organization_access_prevented(client, admin_headers):
    org_a = _create_uni(client, admin_headers, "Org Alpha")
    org_b = _create_uni(client, admin_headers, "Org Beta")

    dept_a = client.post(f"/api/v1/organizations/{org_a}/departments", headers=admin_headers, json={"name": "Dept A", "code": "DA"}).json()["id"]
    fac_a = client.post(f"/api/v1/organizations/{org_a}/faculty", headers=admin_headers, json={"name": "Prof A"}).json()["id"]
    lab_a = client.post(f"/api/v1/organizations/{org_a}/laboratories", headers=admin_headers, json={"name": "Lab A", "code": "LA"}).json()["id"]

    # Accessing/mutating Org A's records via Org B's URL must return 404
    assert client.patch(f"/api/v1/organizations/{org_b}/departments/{dept_a}", headers=admin_headers, json={"name": "Hijack"}).status_code == 404
    assert client.patch(f"/api/v1/organizations/{org_b}/faculty/{fac_a}", headers=admin_headers, json={"name": "Hijack"}).status_code == 404
    assert client.patch(f"/api/v1/organizations/{org_b}/laboratories/{lab_a}", headers=admin_headers, json={"name": "Hijack"}).status_code == 404
    assert client.delete(f"/api/v1/organizations/{org_b}/departments/{dept_a}", headers=admin_headers).status_code == 404
    assert client.delete(f"/api/v1/organizations/{org_b}/faculty/{fac_a}", headers=admin_headers).status_code == 404
    assert client.delete(f"/api/v1/organizations/{org_b}/laboratories/{lab_a}", headers=admin_headers).status_code == 404
    assert (
        client.patch(
            f"/api/v1/organizations/{org_b}/capabilities/department/{dept_a}/verify",
            headers=admin_headers,
            json={"status": "VERIFIED"},
        ).status_code
        == 404
    )

    # Linking Org B's faculty or lab to Org A's department_id must be rejected (422)
    assert (
        client.post(
            f"/api/v1/organizations/{org_b}/faculty",
            headers=admin_headers,
            json={"name": "Cross Fac", "department_id": dept_a},
        ).status_code
        == 422
    )
    assert (
        client.post(
            f"/api/v1/organizations/{org_b}/laboratories",
            headers=admin_headers,
            json={"name": "Cross Lab", "code": "XL", "department_id": dept_a},
        ).status_code
        == 422
    )


# ── Verification Workflow & Audit ───────────────────────────────────────────


def test_capability_verification_transitions_audit_and_metadata(
    client, db_session, admin_headers, citizen_headers, admin_user
):
    org_id = _create_uni(client, admin_headers, "Verification Uni")

    # Client-supplied VERIFIED on creation must be forced to PENDING
    dept_res = client.post(
        f"/api/v1/organizations/{org_id}/departments",
        headers=admin_headers,
        json={"name": "Data Science", "code": "DS", "verification_status": "VERIFIED"},
    )
    assert dept_res.status_code == 201
    assert dept_res.json()["verification_status"] == "PENDING"
    dept_id = dept_res.json()["id"]

    lab_res = client.post(
        f"/api/v1/organizations/{org_id}/laboratories",
        headers=admin_headers,
        json={"name": "AI Lab", "code": "AIL", "verification_status": "VERIFIED"},
    )
    assert lab_res.status_code == 201
    assert lab_res.json()["verification_status"] == "PENDING"
    lab_id = lab_res.json()["id"]

    # Invalid status rejected with 422
    assert (
        client.patch(
            f"/api/v1/organizations/{org_id}/capabilities/department/{dept_id}/verify",
            headers=admin_headers,
            json={"status": "APPROVED"},
        ).status_code
        == 422
    )

    # Unauthorized users cannot verify
    assert client.patch(f"/api/v1/organizations/{org_id}/capabilities/department/{dept_id}/verify", json={"status": "VERIFIED"}).status_code == 401
    assert (
        client.patch(
            f"/api/v1/organizations/{org_id}/capabilities/department/{dept_id}/verify",
            headers=citizen_headers,
            json={"status": "VERIFIED"},
        ).status_code
        == 403
    )

    # UNVERIFIED -> PENDING_VERIFICATION -> VERIFIED
    r1 = client.patch(
        f"/api/v1/organizations/{org_id}/capabilities/department/{dept_id}/verify",
        headers=admin_headers,
        json={"status": "UNVERIFIED", "verification_notes": "Reset to unverified"},
    )
    assert r1.status_code == 200 and r1.json()["verification_status"] == "UNVERIFIED"

    r2 = client.patch(
        f"/api/v1/organizations/{org_id}/capabilities/department/{dept_id}/verify",
        headers=admin_headers,
        json={"status": "PENDING_VERIFICATION", "verification_notes": "Queued for review"},
    )
    assert r2.status_code == 200 and r2.json()["verification_status"] == "PENDING_VERIFICATION"

    r3 = client.patch(
        f"/api/v1/organizations/{org_id}/capabilities/department/{dept_id}/verify",
        headers=admin_headers,
        json={"status": "VERIFIED", "verification_notes": "Confirmed via portal"},
    )
    assert r3.status_code == 200 and r3.json()["verification_status"] == "VERIFIED"

    # PENDING -> REJECTED on laboratory
    r4 = client.patch(
        f"/api/v1/organizations/{org_id}/capabilities/laboratory/{lab_id}/verify",
        headers=admin_headers,
        json={"status": "REJECTED", "verification_notes": "No supporting evidence"},
    )
    assert r4.status_code == 200 and r4.json()["verification_status"] == "REJECTED"

    # Verify verified_by_id & verified_at persisted on DB records
    db_dept = db_session.query(UniversityDepartment).filter(UniversityDepartment.id == dept_id).first()
    assert db_dept is not None
    assert db_dept.verified_by_id == admin_user.id
    assert db_dept.verified_at is not None

    # Verify audit events created with before/after states
    events = (
        db_session.query(AuditEvent)
        .filter(AuditEvent.action == "CAPABILITY_VERIFICATION_UPDATED")
        .order_by(AuditEvent.id.asc())
        .all()
    )
    assert len(events) == 4
    assert events[-2].before_state == {"verification_status": "PENDING_VERIFICATION"}
    assert events[-2].after_state == {"verification_status": "VERIFIED"}
    assert events[-1].after_state == {"verification_status": "REJECTED"}


# ── CSV Import Validation, Commit, Statistics & Rollback ────────────────────


def test_csv_import_validation_edge_cases(client, admin_headers):
    org_id = _create_uni(client, admin_headers, "CSV Validation Uni")

    # 1. Invalid headers
    r_bad_hdr = client.post(
        f"/api/v1/organizations/{org_id}/capabilities/import-preview",
        headers=admin_headers,
        json={"csv_text": "type,title,code\ndepartment,CSE,CSE"},
    )
    assert r_bad_hdr.status_code == 422

    # 2. Empty / whitespace CSV
    assert (
        client.post(
            f"/api/v1/organizations/{org_id}/capabilities/import-preview",
            headers=admin_headers,
            json={"csv_text": ""},
        ).status_code
        == 422
    )
    assert (
        client.post(
            f"/api/v1/organizations/{org_id}/capabilities/import-preview",
            headers=admin_headers,
            json={"csv_text": "     "},
        ).status_code
        == 422
    )

    # Headers-only CSV -> 0 valid, 0 dup, 0 errors
    r_hdr_only = client.post(
        f"/api/v1/organizations/{org_id}/capabilities/import-preview",
        headers=admin_headers,
        json={"csv_text": "kind,name,code\n"},
    )
    assert r_hdr_only.status_code == 200
    assert r_hdr_only.json()["valid_count"] == 0

    # 3. Malformed CSV (NUL byte triggers csv.Error)
    r_malformed = client.post(
        f"/api/v1/organizations/{org_id}/capabilities/import-preview",
        headers=admin_headers,
        json={"csv_text": "kind,name\ndepartment,Bad\x00Row"},
    )
    assert r_malformed.status_code == 422

    # 4. Missing required fields & intra-CSV duplicates
    csv_mixed = (
        "kind,name,code,domains_or_expertise,equipment,source_url\n"
        "department,Water Lab Dept,WLD,Water,,https://uni.edu/wld\n"
        "department,Water Lab Dept,WLD,Water,,https://uni.edu/wld\n"
        "faculty,,FAC,,,\n"
        "unknown,Some Name,SM,,,\n"
    )
    r_mixed = client.post(
        f"/api/v1/organizations/{org_id}/capabilities/import-preview",
        headers=admin_headers,
        json={"csv_text": csv_mixed},
    )
    assert r_mixed.status_code == 200
    body = r_mixed.json()
    assert body["valid_count"] == 1
    assert body["duplicate_count"] == 1
    assert body["error_count"] == 2


def test_csv_import_commit_stats_and_rollback_on_failure(client, db_session, admin_headers):
    org_id = _create_uni(client, admin_headers, "CSV Commit Uni")
    # Seed 1 existing department so DB duplicate detection triggers too
    client.post(f"/api/v1/organizations/{org_id}/departments", headers=admin_headers, json={"name": "Existing Dept", "code": "EX"})

    csv_text = (
        "kind,name,code,domains_or_expertise,equipment,source_url\n"
        "department,Existing Dept,EX,Water,,\n"
        "faculty,Dr. Kavita Nair,KN,Water Quality,,https://uni.edu/kavita\n"
        "laboratory,Sensor Lab,SL,IoT Sensors,Oscilloscope,\n"
        "badkind,Invalid,INV,,,\n"
    )

    # Simulate DB commit failure -> must rollback and NOT leave partial rows
    with patch.object(db_session, "commit", side_effect=SQLAlchemyError("simulated commit error")):
        r_fail = client.post(
            f"/api/v1/organizations/{org_id}/capabilities/import-commit",
            headers=admin_headers,
            json={"csv_text": csv_text},
        )
        assert r_fail.status_code == 500

    caps_after_fail = client.get(f"/api/v1/organizations/{org_id}/capabilities").json()
    assert len(caps_after_fail["faculty_profiles"]) == 0
    assert len(caps_after_fail["laboratories"]) == 0
    assert db_session.query(DataImportBatch).count() == 0

    # Successful commit after preview
    r_ok = client.post(
        f"/api/v1/organizations/{org_id}/capabilities/import-commit",
        headers=admin_headers,
        json={"csv_text": csv_text},
    )
    assert r_ok.status_code == 201
    res = r_ok.json()
    assert res["inserted_count"] == 2
    assert res["duplicate_count"] == 1
    assert res["error_count"] == 1
    assert res["initial_verification_status"] == "PENDING_VERIFICATION"

    batch = db_session.query(DataImportBatch).filter(DataImportBatch.id == res["batch_id"]).first()
    assert batch is not None
    assert batch.total_records == 4
    assert batch.inserted_records == 2
    assert batch.skipped_records == 1
    assert batch.failed_records == 1
    assert batch.import_status == "completed"

    caps = client.get(f"/api/v1/organizations/{org_id}/capabilities").json()
    assert caps["faculty_profiles"][0]["verification_status"] == "PENDING_VERIFICATION"
    assert caps["laboratories"][0]["verification_status"] == "PENDING_VERIFICATION"


# ── Smart Matching Capability Verification & Archive Rules ──────────────────


def test_smart_matching_capability_status_and_explanations(client, db_session, admin_headers, admin_user):
    org_id = _create_uni(client, admin_headers, "Smart Match Uni", district="Kapurthala")

    # 1. VERIFIED lab -> contributes
    l1 = client.post(
        f"/api/v1/organizations/{org_id}/laboratories",
        headers=admin_headers,
        json={"name": "Verified Water Lab", "code": "VWL", "capabilities": ["Spectroscopy Assay"]},
    ).json()["id"]
    client.patch(f"/api/v1/organizations/{org_id}/capabilities/laboratory/{l1}/verify", headers=admin_headers, json={"status": "VERIFIED"})

    # 2. PENDING_VERIFICATION faculty -> contributes tokens but counted as unverified/pending
    f1 = client.post(
        f"/api/v1/organizations/{org_id}/faculty",
        headers=admin_headers,
        json={"name": "Dr. Pending", "expertise_areas": ["IoT Water Sensors"]},
    ).json()["id"]
    client.patch(f"/api/v1/organizations/{org_id}/capabilities/faculty/{f1}/verify", headers=admin_headers, json={"status": "PENDING_VERIFICATION"})

    # 3. UNVERIFIED department -> counted as unverified/pending
    d1 = client.post(
        f"/api/v1/organizations/{org_id}/departments",
        headers=admin_headers,
        json={"name": "Hydrology Dept", "code": "HYD"},
    ).json()["id"]
    client.patch(f"/api/v1/organizations/{org_id}/capabilities/department/{d1}/verify", headers=admin_headers, json={"status": "UNVERIFIED"})

    # 4. REJECTED lab -> excluded completely
    l_rej = client.post(
        f"/api/v1/organizations/{org_id}/laboratories",
        headers=admin_headers,
        json={"name": "Rejected Lab", "code": "RL", "capabilities": ["Drone LiDAR"]},
    ).json()["id"]
    client.patch(f"/api/v1/organizations/{org_id}/capabilities/laboratory/{l_rej}/verify", headers=admin_headers, json={"status": "REJECTED"})

    # 5. ARCHIVED (even if VERIFIED) lab -> excluded completely
    l_arch = client.post(
        f"/api/v1/organizations/{org_id}/laboratories",
        headers=admin_headers,
        json={"name": "Archived Lab", "code": "AL", "capabilities": ["Acoustic Leak Detection"]},
    ).json()["id"]
    client.patch(f"/api/v1/organizations/{org_id}/capabilities/laboratory/{l_arch}/verify", headers=admin_headers, json={"status": "VERIFIED"})
    client.patch(f"/api/v1/organizations/{org_id}/laboratories/{l_arch}", headers=admin_headers, json={"is_archived": True})

    challenge = InnovationChallenge(
        reference_number="CHG-SM-CAP",
        title="Comprehensive Water Diagnostics",
        description="Needs spectroscopy, IoT water sensors, drone lidar, acoustic leak detection, and blockchain ledger.",
        domain="Water & Sanitation",
        district="Kapurthala",
        priority="high",
        created_by_id=admin_user.id,
        status="open",
        required_expertise=["Spectroscopy Assay", "IoT Water Sensors", "Drone LiDAR", "Acoustic Leak Detection", "Blockchain Ledger"],
        required_capabilities=["Spectroscopy Assay", "IoT Water Sensors", "Drone LiDAR", "Acoustic Leak Detection", "Blockchain Ledger"],
    )
    db_session.add(challenge)
    db_session.commit()

    r_match = client.post(f"/api/v1/matching/challenges/{challenge.id}/run", headers=admin_headers, json={})
    assert r_match.status_code == 200
    m = r_match.json()["matches"][0]

    # Verified & active pending/unverified matched; rejected, archived, and absent are in missing_capabilities
    assert "Spectroscopy Assay" not in m["missing_capabilities"]
    assert "IoT Water Sensors" not in m["missing_capabilities"]
    assert "Drone LiDAR" in m["missing_capabilities"]
    assert "Acoustic Leak Detection" in m["missing_capabilities"]
    assert "Blockchain Ledger" in m["missing_capabilities"]
    # Explanation reports 1 verified (l1), 2 unverified/pending (f1 + d1)
    assert "1 verified, 2 unverified/pending" in m["why_recommended"]


# ── Regression & Security ───────────────────────────────────────────────────


def test_regression_aishe_uni_college_and_industry_with_capabilities(
    client, db_session, admin_headers, citizen_headers
):
    uni = AISHEUniversity(
        aishe_code="U-9001",
        name="Regression AISHE University",
        state="Punjab",
        district="Ludhiana",
        website="https://reg-uni.edu.in",
    )
    col = AISHECollege(
        aishe_code="C-9001",
        name="Regression AISHE College",
        state="Punjab",
        district="Ludhiana",
    )
    db_session.add_all([uni, col])
    db_session.commit()
    db_session.refresh(uni)
    db_session.refresh(col)

    # Register university partner WITH initial departments/faculty/labs
    r_uni = client.post(
        f"/api/v1/organizations/from-aishe/{uni.id}",
        headers=admin_headers,
        json={
            "contact_email": "secret@reg-uni.edu.in",
            "departments": [{"name": "CS Dept", "code": "CSE"}],
            "faculty_profiles": [{"name": "Dr. Reg", "expertise_areas": ["AI/ML"]}],
            "laboratories": [{"name": "Reg Lab", "code": "RL1", "capabilities": ["Testing"]}],
        },
    )
    assert r_uni.status_code == 201
    uni_org_id = r_uni.json()["id"]
    assert len(r_uni.json()["departments"]) == 1

    # Register college partner WITH initial departments
    r_col = client.post(
        f"/api/v1/organizations/from-aishe-college/{col.id}",
        headers=admin_headers,
        json={
            "contact_phone": "+91-9999988888",
            "departments": [{"name": "IT Dept", "code": "IT"}],
        },
    )
    assert r_col.status_code == 201
    assert len(r_col.json()["departments"]) == 1

    # Public/citizen privacy protections remain intact
    for hdrs in ({}, citizen_headers):
        pub_detail = client.get(f"/api/v1/organizations/{uni_org_id}", headers=hdrs).json()
        assert "contact_email" not in pub_detail
        assert "contact_phone" not in pub_detail
        assert "verification_notes" not in pub_detail

    # Industry capability editing & verification still works
    ind = Organization(name="Ind Reg Partner", org_type="industry_company", verified_status="VERIFIED", district="Ludhiana", state="Punjab")
    db_session.add(ind)
    db_session.commit()
    db_session.refresh(ind)

    r_ind = client.put(
        f"/api/v1/organizations/{ind.id}/industry-capability",
        headers=admin_headers,
        json={"domains": ["Water & Sanitation"], "tech_stack": ["IoT"], "source_url": "https://ind.example/cap"},
    )
    assert r_ind.status_code == 200
    ic_id = r_ind.json()["id"]
    r_ind_ver = client.patch(
        f"/api/v1/organizations/{ind.id}/capabilities/industry/{ic_id}/verify",
        headers=admin_headers,
        json={"status": "VERIFIED"},
    )
    assert r_ind_ver.status_code == 200
    assert r_ind_ver.json()["verification_status"] == "VERIFIED"

    # Admin-only capability endpoints return 401/403 for anon/citizen
    endpoints = [
        ("POST", f"/api/v1/organizations/{uni_org_id}/capabilities/import-preview", {"csv_text": "kind,name\ndepartment,X"}),
        ("POST", f"/api/v1/organizations/{uni_org_id}/capabilities/import-commit", {"csv_text": "kind,name\ndepartment,X"}),
        ("PATCH", f"/api/v1/organizations/{uni_org_id}/departments/{r_uni.json()['departments'][0]['id']}", {"is_archived": True}),
    ]
    for method, url, payload in endpoints:
        assert client.request(method, url, json=payload).status_code == 401
        assert client.request(method, url, headers=citizen_headers, json=payload).status_code == 403


def test_capabilities_get_privacy_and_archive_filtering(client, admin_headers, citizen_headers):
    org_id = _create_uni(client, admin_headers, "Privacy Cap Uni")

    d_active = client.post(
        f"/api/v1/organizations/{org_id}/departments",
        headers=admin_headers,
        json={"name": "Active Dept", "code": "ACT"},
    ).json()["id"]
    client.patch(
        f"/api/v1/organizations/{org_id}/capabilities/department/{d_active}/verify",
        headers=admin_headers,
        json={"status": "VERIFIED", "verification_notes": "Internal KYC note"},
    )

    d_arch = client.post(
        f"/api/v1/organizations/{org_id}/departments",
        headers=admin_headers,
        json={"name": "Archived Dept", "code": "ARC"},
    ).json()["id"]
    client.patch(
        f"/api/v1/organizations/{org_id}/departments/{d_arch}",
        headers=admin_headers,
        json={"is_archived": True},
    )

    # Unauthenticated and citizen viewers: active only, no internal review fields, include_archived ignored
    for hdrs in ({}, citizen_headers):
        res = client.get(
            f"/api/v1/organizations/{org_id}/capabilities",
            headers=hdrs,
            params={"include_archived": True},
        )
        assert res.status_code == 200
        depts = res.json()["departments"]
        assert len(depts) == 1
        assert depts[0]["name"] == "Active Dept"
        for private_key in ("verification_notes", "verified_by_id", "verified_at"):
            assert private_key not in depts[0]

    # Admin: active only by default, sees internal review fields; include_archived=true returns archived too
    res_adm_default = client.get(f"/api/v1/organizations/{org_id}/capabilities", headers=admin_headers)
    assert res_adm_default.status_code == 200
    adm_depts = res_adm_default.json()["departments"]
    assert len(adm_depts) == 1
    assert adm_depts[0]["verification_notes"] == "Internal KYC note"
    assert adm_depts[0]["verified_by_id"] is not None

    res_adm_arch = client.get(
        f"/api/v1/organizations/{org_id}/capabilities",
        headers=admin_headers,
        params={"include_archived": True},
    )
    assert res_adm_arch.status_code == 200
    assert len(res_adm_arch.json()["departments"]) == 2
