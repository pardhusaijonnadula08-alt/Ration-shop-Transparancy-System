"""Pydantic schemas for Admin entities."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import EmailField


class AdminBase(BaseModel):
    """Shared fields for administrator schemas."""

    full_name: str = Field(min_length=2, max_length=120)
    email: EmailField


class AdminCreate(AdminBase):
    """Payload for creating a new administrator."""

    password: str = Field(min_length=8, max_length=128)


class AdminUpdate(BaseModel):
    """Payload for updating administrator details."""

    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    email: EmailField | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)


class AdminRead(AdminBase):
    """Serialized administrator returned by API responses (excludes password hash)."""

    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
