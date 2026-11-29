from datetime import datetime
from typing import TYPE_CHECKING, Any, Optional

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.enums import (
    DataQualityResolutionStatus,
    DataQualitySeverity,
    ImportStatus,
    ParentRelationshipStatus,
)

if TYPE_CHECKING:
    from app.models.models import Organization, User


class AISHEUniversity(Base):
    """Canonical AISHE Indian University directory entry."""

    __tablename__ = "aishe_universities"
    __table_args__ = (
        CheckConstraint("aishe_code <> ''", name="ck_aishe_universities_code_nonempty"),
        CheckConstraint(
            "establishment_year IS NULL OR (establishment_year >= 1700 AND establishment_year <= 2100)",
            name="ck_aishe_universities_est_year",
        ),
        Index("ix_aishe_universities_state_district", "state", "district"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    aishe_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    state: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    district: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    website: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    establishment_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    university_type: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    source_file: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    source_dataset: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    source_record: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    colleges: Mapped[list["AISHECollege"]] = relationship(
        back_populates="parent_university",
        foreign_keys="AISHECollege.parent_university_id",
    )
    organizations: Mapped[list["Organization"]] = relationship(
        back_populates="aishe_university",
        foreign_keys="Organization.aishe_university_id",
    )


class AISHECollege(Base):
    """Canonical AISHE Indian College directory entry with optional parent university link."""

    __tablename__ = "aishe_colleges"
    __table_args__ = (
        CheckConstraint("aishe_code <> ''", name="ck_aishe_colleges_code_nonempty"),
        CheckConstraint(
            "establishment_year IS NULL OR (establishment_year >= 1700 AND establishment_year <= 2100)",
            name="ck_aishe_colleges_est_year",
        ),
        CheckConstraint(
            "parent_relationship_status IN ("
            "'MATCHED', 'MISSING_PARENT_CODE', 'INVALID_PARENT_CODE', "
            "'UNIVERSITY_NOT_FOUND', 'UNIVERSITY_NAME_MISMATCH', 'NEEDS_REVIEW'"
            ")",
            name="ck_aishe_colleges_parent_status",
        ),
        Index("ix_aishe_colleges_state_district", "state", "district"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    aishe_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    state: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    district: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    website: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    establishment_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    management: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    college_type: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    reported_university_code: Mapped[Optional[str]] = mapped_column(
        String(64), nullable=True, index=True
    )
    reported_university_name: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    reported_university_type: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    parent_university_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("aishe_universities.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    parent_relationship_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=ParentRelationshipStatus.NEEDS_REVIEW.value,
        index=True,
    )
    source_file: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    source_dataset: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    source_record: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    parent_university: Mapped[Optional["AISHEUniversity"]] = relationship(
        back_populates="colleges",
        foreign_keys=[parent_university_id],
    )
    organizations: Mapped[list["Organization"]] = relationship(
        back_populates="aishe_college",
        foreign_keys="Organization.aishe_college_id",
    )


class DataImportBatch(Base):
    """Tracks bulk AISHE dataset import runs and record-level counts."""

    __tablename__ = "data_import_batches"
    __table_args__ = (
        CheckConstraint("total_records >= 0", name="ck_data_import_batches_total_nonneg"),
        CheckConstraint("inserted_records >= 0", name="ck_data_import_batches_inserted_nonneg"),
        CheckConstraint("updated_records >= 0", name="ck_data_import_batches_updated_nonneg"),
        CheckConstraint("skipped_records >= 0", name="ck_data_import_batches_skipped_nonneg"),
        CheckConstraint("failed_records >= 0", name="ck_data_import_batches_failed_nonneg"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dataset_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    source_file: Mapped[str] = mapped_column(String(500), nullable=False)
    total_records: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    inserted_records: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    updated_records: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    skipped_records: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failed_records: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    import_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=ImportStatus.PENDING.value,
        index=True,
    )
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    error_summary: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    quality_issues: Mapped[list["DataQualityIssue"]] = relationship(
        back_populates="import_batch",
        cascade="all, delete-orphan",
    )


class DataQualityIssue(Base):
    """Logs data-quality discrepancies discovered during dataset audits or imports."""

    __tablename__ = "data_quality_issues"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dataset_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    record_identifier: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    issue_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default=DataQualitySeverity.WARNING.value,
        index=True,
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    source_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    suggested_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    resolution_status: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
        default=DataQualityResolutionStatus.OPEN.value,
        index=True,
    )
    resolved_by: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    import_batch_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("data_import_batches.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    created_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    import_batch: Mapped[Optional["DataImportBatch"]] = relationship(
        back_populates="quality_issues"
    )
    resolver: Mapped[Optional["User"]] = relationship(foreign_keys=[resolved_by])
