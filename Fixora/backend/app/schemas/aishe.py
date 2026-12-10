"""Pydantic v2 schemas for AISHE University & College directory, import batches, and data quality."""

from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# AISHE University schemas
# ---------------------------------------------------------------------------


class AISHEUniversityListItem(BaseModel):
    """Lightweight university list item — used in paginated responses."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    aishe_code: str
    name: str
    state: Optional[str] = None
    district: Optional[str] = None
    university_type: Optional[str] = None
    establishment_year: Optional[int] = None
    location: Optional[str] = None
    registered_organization_id: Optional[int] = None
    registered_verification_status: Optional[str] = None


class AISHEUniversityOut(BaseModel):
    """Full university record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    aishe_code: str
    name: str
    state: Optional[str] = None
    district: Optional[str] = None
    website: Optional[str] = None
    establishment_year: Optional[int] = None
    location: Optional[str] = None
    university_type: Optional[str] = None
    source_file: Optional[str] = None
    source_dataset: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    registered_organization_id: Optional[int] = None
    registered_verification_status: Optional[str] = None


class PaginatedUniversities(BaseModel):
    """Paginated list of AISHE universities."""

    items: List[AISHEUniversityListItem]
    total: int
    page: int
    page_size: int
    total_pages: int


# ---------------------------------------------------------------------------
# AISHE College schemas
# ---------------------------------------------------------------------------


class AISHECollegeListItem(BaseModel):
    """Lightweight college list item — used in paginated responses."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    aishe_code: str
    name: str
    state: Optional[str] = None
    district: Optional[str] = None
    management: Optional[str] = None
    college_type: Optional[str] = None
    parent_relationship_status: str
    reported_university_name: Optional[str] = None
    registered_organization_id: Optional[int] = None
    registered_verification_status: Optional[str] = None


class AISHECollegeOut(BaseModel):
    """Full college record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    aishe_code: str
    name: str
    state: Optional[str] = None
    district: Optional[str] = None
    website: Optional[str] = None
    establishment_year: Optional[int] = None
    location: Optional[str] = None
    management: Optional[str] = None
    college_type: Optional[str] = None
    reported_university_code: Optional[str] = None
    reported_university_name: Optional[str] = None
    reported_university_type: Optional[str] = None
    parent_university_id: Optional[int] = None
    parent_relationship_status: str
    source_file: Optional[str] = None
    source_dataset: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    registered_organization_id: Optional[int] = None
    registered_verification_status: Optional[str] = None


class PaginatedColleges(BaseModel):
    """Paginated list of AISHE colleges."""

    items: List[AISHECollegeListItem]
    total: int
    page: int
    page_size: int
    total_pages: int


# ---------------------------------------------------------------------------
# Data Import Batch schemas
# ---------------------------------------------------------------------------


class DataImportBatchOut(BaseModel):
    """Import batch summary."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    dataset_name: str
    source_file: str
    total_records: int
    inserted_records: int
    updated_records: int
    skipped_records: int
    failed_records: int
    import_status: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_summary: Optional[Any] = None
    created_at: Optional[datetime] = None


class PaginatedImportBatches(BaseModel):
    """Paginated list of import batches."""

    items: List[DataImportBatchOut]
    total: int
    page: int
    page_size: int
    total_pages: int


# ---------------------------------------------------------------------------
# Data Quality Issue schemas
# ---------------------------------------------------------------------------


class DataQualityIssueOut(BaseModel):
    """Data quality issue record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    dataset_type: str
    record_identifier: str
    issue_type: str
    severity: str
    description: str
    source_value: Optional[str] = None
    suggested_value: Optional[str] = None
    resolution_status: str
    resolved_by: Optional[int] = None
    resolved_at: Optional[datetime] = None
    import_batch_id: Optional[int] = None
    created_at: Optional[datetime] = None


class PaginatedQualityIssues(BaseModel):
    """Paginated list of data quality issues."""

    items: List[DataQualityIssueOut]
    total: int
    page: int
    page_size: int
    total_pages: int


# ---------------------------------------------------------------------------
# Stats schema
# ---------------------------------------------------------------------------


class AISHEStats(BaseModel):
    """Aggregate statistics for the AISHE directory."""

    total_universities: int
    total_colleges: int
    states_covered: int
    unmatched_colleges: int
    last_import: Optional[datetime] = None
