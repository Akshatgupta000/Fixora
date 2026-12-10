"""Integration tests for the AISHE Directory API endpoints."""

from datetime import datetime, timezone

from app.models.aishe import (
    AISHECollege,
    AISHEUniversity,
    DataImportBatch,
    DataQualityIssue,
)
from app.models.enums import (
    DataQualityResolutionStatus,
    DataQualitySeverity,
    ImportStatus,
    ParentRelationshipStatus,
)


def _seed_aishe_data(db_session):
    u1 = AISHEUniversity(
        aishe_code="U-0496",
        name="Aligarh Muslim University, Aligarh",
        state="Uttar Pradesh",
        district="Aligarh",
        website="https://www.amu.ac.in/",
        establishment_year=1875,
        location="Urban",
        university_type="Central University",
        source_file="University-Central University.xlsx",
        source_dataset="aishe_universities",
    )
    u2 = AISHEUniversity(
        aishe_code="U-0500",
        name="Banaras Hindu University, Banaras",
        state="Uttar Pradesh",
        district="Varanasi",
        website="www.bhu.ac.in",
        establishment_year=1916,
        location="Urban",
        university_type="Central University",
        source_file="University-Central University.xlsx",
        source_dataset="aishe_universities",
    )
    u3 = AISHEUniversity(
        aishe_code="U-0006",
        name="Andhra University, Visakhapatnam",
        state="Andhra Pradesh",
        district="Visakhapatnam",
        establishment_year=1926,
        location="Urban",
        university_type="State Public University",
        source_file="University-State Public University.xlsx",
        source_dataset="aishe_universities",
    )
    db_session.add_all([u1, u2, u3])
    db_session.flush()

    c1 = AISHECollege(
        aishe_code="C-10001",
        name="Sample Affiliated Science College",
        state="Uttar Pradesh",
        district="Aligarh",
        establishment_year=1998,
        location="Urban",
        management="Private Aided",
        college_type="Affiliated College",
        reported_university_code="U-0496",
        reported_university_name="Aligarh Muslim University, Aligarh",
        parent_university_id=u1.id,
        parent_relationship_status=ParentRelationshipStatus.MATCHED.value,
        source_dataset="aishe_colleges",
    )
    c2 = AISHECollege(
        aishe_code="C-10002",
        name="Unmatched Nursing Institute",
        state="Assam",
        district="Barpeta",
        management="Private Un-Aided",
        college_type="Affiliated College",
        reported_university_code="U-",
        reported_university_name="Some Health University",
        parent_university_id=None,
        parent_relationship_status=ParentRelationshipStatus.INVALID_PARENT_CODE.value,
        source_dataset="aishe_colleges",
    )
    db_session.add_all([c1, c2])

    batch = DataImportBatch(
        dataset_name="aishe_colleges",
        source_file="colleges/AISHE_University_College_Reconciliation_Audit.xlsx",
        total_records=2,
        inserted_records=2,
        updated_records=0,
        skipped_records=0,
        failed_records=0,
        import_status=ImportStatus.COMPLETED.value,
        started_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc),
    )
    db_session.add(batch)
    db_session.flush()

    issue = DataQualityIssue(
        dataset_type="aishe_colleges",
        record_identifier="C-10002",
        issue_type=ParentRelationshipStatus.INVALID_PARENT_CODE.value,
        severity=DataQualitySeverity.ERROR.value,
        description="Malformed parent university code 'U-'.",
        source_value="U-",
        suggested_value="Some Health University",
        resolution_status=DataQualityResolutionStatus.OPEN.value,
        import_batch_id=batch.id,
    )
    db_session.add(issue)
    db_session.commit()


def test_aishe_stats_endpoint(client, db_session):
    _seed_aishe_data(db_session)
    res = client.get("/api/v1/aishe/stats")
    assert res.status_code == 200
    data = res.json()
    assert data["total_universities"] == 3
    assert data["total_colleges"] == 2
    assert data["states_covered"] == 2
    assert data["unmatched_colleges"] == 1
    assert data["last_import"] is not None


def test_list_and_filter_universities(client, db_session):
    _seed_aishe_data(db_session)
    res = client.get("/api/v1/aishe/universities?page=1&page_size=2")
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 3
    assert len(body["items"]) == 2
    assert body["total_pages"] == 2

    res_state = client.get("/api/v1/aishe/universities?state=Andhra")
    assert res_state.status_code == 200
    assert res_state.json()["total"] == 1
    assert res_state.json()["items"][0]["aishe_code"] == "U-0006"

    res_search = client.get("/api/v1/aishe/universities?search=Aligarh")
    assert res_search.status_code == 200
    assert res_search.json()["total"] == 1
    assert res_search.json()["items"][0]["aishe_code"] == "U-0496"


def test_get_university_by_code(client, db_session):
    _seed_aishe_data(db_session)
    res = client.get("/api/v1/aishe/universities/u-0496")
    assert res.status_code == 200
    assert res.json()["name"] == "Aligarh Muslim University, Aligarh"

    missing = client.get("/api/v1/aishe/universities/U-99999")
    assert missing.status_code == 404


def test_list_and_get_colleges(client, db_session):
    _seed_aishe_data(db_session)
    res = client.get(
        "/api/v1/aishe/colleges?parent_relationship_status=INVALID_PARENT_CODE"
    )
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 1
    assert body["items"][0]["aishe_code"] == "C-10002"

    by_parent_code = client.get("/api/v1/aishe/colleges?parent_university_code=u-0496")
    assert by_parent_code.status_code == 200
    assert by_parent_code.json()["total"] == 1
    assert by_parent_code.json()["items"][0]["aishe_code"] == "C-10001"

    detail = client.get("/api/v1/aishe/colleges/c-10001")
    assert detail.status_code == 200
    assert detail.json()["parent_relationship_status"] == "MATCHED"
    parent_id = detail.json()["parent_university_id"]
    assert parent_id is not None

    by_parent_id = client.get(f"/api/v1/aishe/colleges?parent_university_id={parent_id}")
    assert by_parent_id.status_code == 200
    assert by_parent_id.json()["total"] == 1
    assert by_parent_id.json()["items"][0]["aishe_code"] == "C-10001"

    # Invalid pagination query parameter -> 422
    bad_page = client.get("/api/v1/aishe/colleges?page=0")
    assert bad_page.status_code == 422

    missing = client.get("/api/v1/aishe/colleges/C-999999")
    assert missing.status_code == 404


def test_import_batches_and_quality_issues_require_officer_or_admin(
    client, db_session, citizen_headers, admin_headers
):
    _seed_aishe_data(db_session)

    # Unauthenticated -> 401
    assert client.get("/api/v1/aishe/import/batches").status_code == 401
    assert client.get("/api/v1/aishe/import/quality-issues").status_code == 401

    # Citizen -> 403
    assert (
        client.get("/api/v1/aishe/import/batches", headers=citizen_headers).status_code
        == 403
    )
    assert (
        client.get(
            "/api/v1/aishe/import/quality-issues", headers=citizen_headers
        ).status_code
        == 403
    )

    # Admin -> 200
    batches_res = client.get("/api/v1/aishe/import/batches", headers=admin_headers)
    assert batches_res.status_code == 200
    assert batches_res.json()["total"] == 1

    issues_res = client.get(
        "/api/v1/aishe/import/quality-issues?resolution_status=open",
        headers=admin_headers,
    )
    assert issues_res.status_code == 200
    assert issues_res.json()["total"] == 1
    assert issues_res.json()["items"][0]["record_identifier"] == "C-10002"
