"""Pydantic schemas for Merchant management endpoints."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, field_validator

from app.core.security import validate_password_strength
from app.models.merchant import AccountStatus
from app.schemas.common import EmailField, PhoneField, _strip_text

MerchantNameField = Annotated[
    str,
    BeforeValidator(_strip_text),
    Field(min_length=2, max_length=120, description="Merchant full name"),
]


class MerchantBase(BaseModel):
    """Shared fields for merchant schemas."""

    full_name: MerchantNameField
    email: EmailField
    phone_number: PhoneField


class MerchantCreate(MerchantBase):
    """Payload for an administrator to create a merchant account."""

    password: str = Field(
        min_length=1,
        max_length=256,
        description="Initial merchant password (8 chars minimum, 72 UTF-8 bytes maximum)",
    )
    account_status: AccountStatus = AccountStatus.ACTIVE

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        """Validate password length and bcrypt 72-byte constraints."""
        return validate_password_strength(value)


class MerchantUpdate(BaseModel):
    """Payload for updating merchant profile details."""

    full_name: MerchantNameField | None = None
    email: EmailField | None = None
    phone_number: PhoneField | None = None
    password: str | None = Field(
        default=None,
        min_length=1,
        max_length=256,
        description="Optional replacement password (8 chars minimum, 72 UTF-8 bytes maximum)",
    )

    @field_validator("password")
    @classmethod
    def validate_optional_password(cls, value: str | None) -> str | None:
        """Validate replacement password when provided."""
        if value is None:
            return None
        return validate_password_strength(value)


class MerchantRead(MerchantBase):
    """Serialized merchant returned by API responses (excludes password hash)."""

    id: int
    admin_id: int | None = None
    account_status: AccountStatus
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
