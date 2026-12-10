from datetime import datetime
from typing import Optional

from sqlalchemy import CheckConstraint, DateTime, Index, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class Institution(Base):
    """Centralized AISHE educational institution directory."""

    __tablename__ = "institutions"
    __table_args__ = (
        CheckConstraint(
            "aishe_code IS NULL OR aishe_code <> ''",
            name="ck_institutions_aishe_code_nonempty",
        ),
        Index("ix_institutions_state_district", "state", "district"),
        Index("ix_institutions_type_state", "institution_type", "state"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    aishe_code: Mapped[Optional[str]] = mapped_column(
        String(32), unique=True, nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    institution_type: Mapped[Optional[str]] = mapped_column(
        String(120), nullable=True, index=True
    )
    state: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    district: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    website: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    establishment_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    address: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    source: Mapped[str] = mapped_column(String(120), nullable=False, default="AISHE")
    academic_year: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    created_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
