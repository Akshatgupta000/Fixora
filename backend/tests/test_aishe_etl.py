"""Unit tests for AISHE ETL pipeline invariants (in-memory SQLite, mocked Excel rows)."""

from unittest.mock import patch

from sqlalchemy import select

from app.models.aishe import (
    AISHECollege,
    AISHEUniversity,
    DataImportBatch,
    DataQualityIssue,
)
from app.models.enums import ParentRelationshipStatus
from app.scripts import import_aishe


def _mock_uni_rows():
    return [
        {
            "Aishe Code": "U-0496",
            "Name": "Aligarh Muslim University, Aligarh",
            "State": "Uttar Pradesh",
            "District": "Aligarh",
            "Website": "https://www.amu.ac.in/",
            "Year Of Establishment": "1875",
            "Location": "Urban",
        },
        {
            # Missing AISHE code -> should be skipped
            "Aishe Code": "",
            "Name": "Invalid Blank Code University",
            "State": "Uttar Pradesh",
            "District": "Agra",
        },
    ]


def _mock_college_rows():
    return [
        {
            "aishe_code": "C-10001",
            "Name": "Matched Science College",
            "State": "Uttar Pradesh",
            "District": "Aligarh",
            "Year Of Establishment": "1998",
            "Location": "Urban",
            "management": "Private Aided",
            "College Type": "Affiliated College",
            "university_aishe_code": "U-0496",
            "university_name": "Aligarh Muslim University, Aligarh",
            "university_type": "Central University",
            "parent_code_status": "MATCHED",
            "university_name_check": "MATCH",
            "source_file": "College-Affiliated College.xlsx",
        },
        {
            "aishe_code": "C-10002",
            "Name": "Name Mismatch College",
            "State": "Uttar Pradesh",
            "District": "Aligarh",
            "university_aishe_code": "U-0496",
            "university_name": "Different University Name",
            "reference_university_name": "Aligarh Muslim University, Aligarh",
            "parent_code_status": "MATCHED",
            "university_name_check": "NAME MISMATCH",
        },
        {
            "aishe_code": "C-10003",
            "Name": "Missing Parent Code College",
            "State": "Uttar Pradesh",
            "District": "Lucknow",
            "university_aishe_code": None,
            "university_name": "University of Lucknow",
            "parent_code_status": "MISSING",
            "university_name_check": "NO PARENT CODE",
        },
        {
            "aishe_code": "C-10004",
            "Name": "Invalid Parent Code College",
            "State": "Assam",
            "District": "Barpeta",
            "university_aishe_code": "U-",
            "university_name": "Some Health University",
            "parent_code_status": "INVALID FORMAT",
            "university_name_check": "INVALID PARENT CODE",
        },
        {
            "aishe_code": "C-10005",
            "Name": "University Not Found College",
            "State": "Kerala",
            "District": "Kannur",
            "university_aishe_code": "U-9999",
            "university_name": "Unknown University",
            "parent_code_status": "MATCHED",
            "university_name_check": "MATCH",
        },
    ]


def test_etl_dry_run_does_not_modify_db(db_session):
    with (
        patch.dict(import_aishe._UNIVERSITY_FILES, {"University-Central University.xlsx": "Central University"}, clear=True),
        patch("app.scripts.import_aishe.Path.exists", return_value=True),
        patch("app.scripts.import_aishe._read_sheet", return_value=_mock_uni_rows()),
    ):
        summary = import_aishe.import_universities(db_session, dry_run=True)
        db_session.rollback()

    assert summary["inserted"] == 1
    assert summary["skipped"] == 1
    assert db_session.execute(select(AISHEUniversity)).scalars().all() == []
    assert db_session.execute(select(DataImportBatch)).scalars().all() == []


def test_etl_idempotent_universities_and_colleges_with_anomalies(db_session):
    # 1. Import universities independently
    with (
        patch.dict(import_aishe._UNIVERSITY_FILES, {"University-Central University.xlsx": "Central University"}, clear=True),
        patch("app.scripts.import_aishe.Path.exists", return_value=True),
        patch("app.scripts.import_aishe._read_sheet", return_value=_mock_uni_rows()),
    ):
        uni_res_1 = import_aishe.import_universities(db_session, dry_run=False)
        db_session.commit()

    assert uni_res_1 == {"inserted": 1, "updated": 0, "skipped": 1, "failed": 0}

    # Re-run universities -> updates existing, no duplicates
    with (
        patch.dict(import_aishe._UNIVERSITY_FILES, {"University-Central University.xlsx": "Central University"}, clear=True),
        patch("app.scripts.import_aishe.Path.exists", return_value=True),
        patch("app.scripts.import_aishe._read_sheet", return_value=_mock_uni_rows()),
    ):
        uni_res_2 = import_aishe.import_universities(db_session, dry_run=False)
        db_session.commit()

    assert uni_res_2 == {"inserted": 0, "updated": 1, "skipped": 1, "failed": 0}
    assert len(db_session.execute(select(AISHEUniversity)).scalars().all()) == 1

    # 2. Import colleges independently
    with (
        patch("app.scripts.import_aishe.Path.exists", return_value=True),
        patch("app.scripts.import_aishe._read_sheet", return_value=_mock_college_rows()),
    ):
        col_res_1 = import_aishe.import_colleges(db_session, dry_run=False)
        db_session.commit()

    assert col_res_1 == {
        "inserted": 5,
        "updated": 0,
        "skipped": 0,
        "failed": 0,
        "quality_issues": 4,
    }

    colleges = {
        c.aishe_code: c
        for c in db_session.execute(select(AISHECollege)).scalars().all()
    }
    assert len(colleges) == 5
    assert colleges["C-10001"].parent_relationship_status == ParentRelationshipStatus.MATCHED.value
    assert colleges["C-10001"].parent_university_id is not None

    assert colleges["C-10002"].parent_relationship_status == ParentRelationshipStatus.UNIVERSITY_NAME_MISMATCH.value
    assert colleges["C-10003"].parent_relationship_status == ParentRelationshipStatus.MISSING_PARENT_CODE.value
    assert colleges["C-10003"].parent_university_id is None
    assert colleges["C-10004"].parent_relationship_status == ParentRelationshipStatus.INVALID_PARENT_CODE.value
    assert colleges["C-10004"].parent_university_id is None
    assert colleges["C-10005"].parent_relationship_status == ParentRelationshipStatus.UNIVERSITY_NOT_FOUND.value
    assert colleges["C-10005"].parent_university_id is None

    # Re-run colleges -> updates in-place, no duplicate colleges or duplicate quality issues
    with (
        patch("app.scripts.import_aishe.Path.exists", return_value=True),
        patch("app.scripts.import_aishe._read_sheet", return_value=_mock_college_rows()),
    ):
        col_res_2 = import_aishe.import_colleges(db_session, dry_run=False)
        db_session.commit()

    assert col_res_2["inserted"] == 0
    assert col_res_2["updated"] == 5
    assert col_res_2["quality_issues"] == 0
    assert len(db_session.execute(select(AISHECollege)).scalars().all()) == 5
    assert len(db_session.execute(select(DataQualityIssue)).scalars().all()) == 4
