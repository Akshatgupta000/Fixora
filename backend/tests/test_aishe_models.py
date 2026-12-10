import pytest
from sqlalchemy.exc import IntegrityError

from app.database.base import Base
from app.models import (
    AISHECollege,
    AISHEUniversity,
    DataImportBatch,
    DataQualityIssue,
    Organization,
)
from app.models.enums import (
    DataQualityResolutionStatus,
    DataQualitySeverity,
    ImportStatus,
    OrgType,
    ParentRelationshipStatus,
)


def test_aishe_tables_registered_in_base_metadata():
    """All four AISHE tables must be registered on the shared Base.metadata."""
    expected_tables = {
        "aishe_universities",
        "aishe_colleges",
        "data_import_batches",
        "data_quality_issues",
    }
    assert expected_tables.issubset(set(Base.metadata.tables.keys()))


def test_unique_university_aishe_code(db_session):
    """AISHEUniversity enforces unique aishe_code."""
    uni1 = AISHEUniversity(
        aishe_code="U-0496",
        name="Aligarh Muslim University, Aligarh",
        state="Uttar Pradesh",
        district="Aligarh",
        university_type="Central University",
    )
    db_session.add(uni1)
    db_session.commit()

    uni2 = AISHEUniversity(
        aishe_code="U-0496",
        name="Duplicate University Entry",
        state="Uttar Pradesh",
        district="Aligarh",
    )
    db_session.add(uni2)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_unique_college_aishe_code(db_session):
    """AISHECollege enforces unique aishe_code."""
    col1 = AISHECollege(
        aishe_code="C-10001",
        name="Sample Engineering College",
        state="Maharashtra",
        district="Pune",
        parent_relationship_status=ParentRelationshipStatus.MISSING_PARENT_CODE.value,
    )
    db_session.add(col1)
    db_session.commit()

    col2 = AISHECollege(
        aishe_code="C-10001",
        name="Duplicate College Entry",
        state="Maharashtra",
        district="Pune",
        parent_relationship_status=ParentRelationshipStatus.MISSING_PARENT_CODE.value,
    )
    db_session.add(col2)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_college_with_valid_parent_university(db_session):
    """AISHECollege links to AISHEUniversity via parent_university_id."""
    uni = AISHEUniversity(
        aishe_code="U-0306",
        name="Indian Institute of Technology, Bombay",
        state="Maharashtra",
        district="Mumbai",
        university_type="Institute of National Importance",
        establishment_year=1958,
    )
    db_session.add(uni)
    db_session.flush()

    college = AISHECollege(
        aishe_code="C-20001",
        name="Affiliated Technical Institute",
        state="Maharashtra",
        district="Mumbai",
        management="Private Un-Aided",
        college_type="Affiliated College",
        reported_university_code="U-0306",
        reported_university_name="Indian Institute of Technology, Bombay",
        parent_university_id=uni.id,
        parent_relationship_status=ParentRelationshipStatus.MATCHED.value,
    )
    db_session.add(college)
    db_session.commit()
    db_session.refresh(college)
    db_session.refresh(uni)

    assert college.parent_university_id == uni.id
    assert college.parent_university.aishe_code == "U-0306"
    assert len(uni.colleges) == 1
    assert uni.colleges[0].aishe_code == "C-20001"


def test_college_without_parent_university(db_session):
    """AISHECollege can exist with parent_university_id=None for missing/unmatched codes."""
    college = AISHECollege(
        aishe_code="C-30001",
        name="Unlinked Autonomous College",
        state="Karnataka",
        district="Bengaluru Urban",
        reported_university_code=None,
        reported_university_name=None,
        parent_university_id=None,
        parent_relationship_status=ParentRelationshipStatus.MISSING_PARENT_CODE.value,
    )
    db_session.add(college)
    db_session.commit()
    db_session.refresh(college)

    assert college.id is not None
    assert college.parent_university_id is None
    assert college.parent_university is None
    assert college.parent_relationship_status == "MISSING_PARENT_CODE"


def test_organization_without_aishe_link(db_session):
    """Operational Organization (e.g. university or gov dept) can exist without AISHE link."""
    org = Organization(
        name="Municipal Innovation Cell",
        org_type=OrgType.GOVERNMENT_DEPT.value,
        district="Lucknow",
        state="Uttar Pradesh",
    )
    db_session.add(org)
    db_session.commit()
    db_session.refresh(org)

    assert org.id is not None
    assert org.aishe_university_id is None
    assert org.aishe_college_id is None
    assert org.aishe_university is None
    assert org.aishe_college is None


def test_industry_organization_without_aishe_link(db_session):
    """Industry Organization works without any AISHE directory association."""
    industry_org = Organization(
        name="Apex Civic Tech Pvt Ltd",
        org_type=OrgType.INDUSTRY_COMPANY.value,
        district="Bengaluru",
        state="Karnataka",
    )
    db_session.add(industry_org)
    db_session.commit()
    db_session.refresh(industry_org)

    assert industry_org.id is not None
    assert industry_org.org_type == "industry_company"
    assert industry_org.aishe_university_id is None
    assert industry_org.aishe_college_id is None


def test_import_batch_and_quality_issue_relationship(db_session):
    """DataImportBatch and DataQualityIssue persist and link properly."""
    batch = DataImportBatch(
        dataset_name="aishe_colleges",
        source_file="AISHE_University_College_Reconciliation_Audit.xlsx",
        total_records=54333,
        inserted_records=54274,
        skipped_records=59,
        import_status=ImportStatus.COMPLETED_WITH_ERRORS.value,
    )
    db_session.add(batch)
    db_session.flush()

    issue = DataQualityIssue(
        dataset_type="aishe_college",
        record_identifier="C-99999",
        issue_type="INVALID_PARENT_CODE",
        severity=DataQualitySeverity.WARNING.value,
        description="Malformed parent university code 'U-'",
        source_value="U-",
        resolution_status=DataQualityResolutionStatus.OPEN.value,
        import_batch_id=batch.id,
    )
    db_session.add(issue)
    db_session.commit()
    db_session.refresh(batch)

    assert len(batch.quality_issues) == 1
    assert batch.quality_issues[0].record_identifier == "C-99999"
