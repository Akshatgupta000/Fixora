from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class InstitutionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    aishe_code: Optional[str] = None
    name: str
    institution_type: Optional[str] = None
    state: Optional[str] = None
    district: Optional[str] = None
    website: Optional[str] = None
    establishment_year: Optional[int] = None
    location: Optional[str] = None
    address: Optional[str] = None
    source: str
    academic_year: Optional[str] = None
    created_at: Optional[datetime] = None


class InstitutionListResponse(BaseModel):
    items: list[InstitutionOut]
    total: int
    skip: int
    limit: int
