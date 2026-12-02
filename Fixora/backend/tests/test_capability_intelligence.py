"""Tests for University/College/Industry Capability Intelligence, Verification, CSV Import & Matching."""

from app.models.aishe import DataImportBatch
from app.models.models import AuditEvent, InnovationChallenge


def test_capability_edit_archive_verify_csv_import_and_matching(
    client, db_session, admin_headers, citizen_headers, admin_user
):
    r_org = client.post(
        "/api/v1/organizations",
        headers=admin_headers,
        json={
            "name": "Capability Intelligence University",
            "org_type": "university",
            "state": "Punjab",
            "district": "Kapurthala",
            "areas_of_expertise": ["Water & Sanitation"],
        },
    )
    assert r_org.status_code == 201
    org_id = r_org.json()["id"]

    # 1. Add department, faculty, and laboratory with source_url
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

    # 2. Verify & Reject capability records (RBAC enforced)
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

    # 3. Edit & Soft-Archive faculty
    r_arch = client.patch(
        f"/api/v1/organizations/{org_id}/faculty/{fac_id}",
        headers=admin_headers,
        json={"is_archived": True},
    )
    assert r_arch.status_code == 200
    assert r_arch.json()["is_archived"] is True

    # 4. Smart Matching ignores rejected lab & archived faculty, and reports verified vs unverified counts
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
    # Rejected lab's "Spectroscopy Assay" and archived faculty's "IoT Water Sensors" were NOT used
    assert "Spectroscopy Assay" in m["missing_capabilities"]
    assert "IoT Sensors" in m["missing_capabilities"]
    assert "1 verified, 0 unverified/pending" in m["why_recommended"]

    # 5. CSV Import Preview & Commit (never auto-verifies, detects duplicates, records DataImportBatch)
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
