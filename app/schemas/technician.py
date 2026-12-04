
from datetime import datetime

from pydantic import Field

from app.schemas.common import SchemaBase


class TechnicianCreate(SchemaBase):
    """Schema for creating a technician profile."""

    user_id: int = Field(..., gt=0)

    specialities: list[str] = Field(
        default_factory=list,
    )

    is_active: bool = True


class TechnicianUpdate(SchemaBase):
    """Schema for updating a technician."""

    specialities: list[str] | None = None

    is_active: bool | None = None


class TechnicianResponse(SchemaBase):
    """Technician response."""

    id: int
    user_id: int
    specialities: list[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime
