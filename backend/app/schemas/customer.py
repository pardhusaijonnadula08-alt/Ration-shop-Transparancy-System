"""Pydantic schemas for ration shop customer record management."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from app.models.customer import RationCardType
from app.schemas.common import PhoneField, RationCardField, _normalize_whitespace

CustomerNameField = Annotated[
    str,
    BeforeValidator(_normalize_whitespace),
    Field(min_length=2, max_length=120, description="Head of family full name"),
]
CustomerAddressField = Annotated[
    str,
    BeforeValidator(_normalize_whitespace),
    Field(min_length=5, max_length=255, description="Household street address"),
]


class CustomerCreate(BaseModel):
    """Payload to register a customer under an assigned ration shop."""

    model_config = ConfigDict(extra="forbid")

    ration_card_number: RationCardField
    card_type: RationCardType = RationCardType.PHH
    head_of_family: CustomerNameField
    phone_number: PhoneField
    address: CustomerAddressField
    family_members_count: int = Field(ge=1, le=50)


class CustomerUpdate(BaseModel):
    """Payload to update an existing customer in an assigned ration shop."""

    model_config = ConfigDict(extra="forbid")

    ration_card_number: RationCardField | None = None
    card_type: RationCardType | None = None
    head_of_family: CustomerNameField | None = None
    phone_number: PhoneField | None = None
    address: CustomerAddressField | None = None
    family_members_count: int | None = Field(default=None, ge=1, le=50)
    is_active: bool | None = None


class CustomerRead(BaseModel):
    """Serialized customer record returned for shop-scoped customer management."""

    id: int
    shop_id: int
    ration_card_number: str
    card_type: RationCardType
    head_of_family: str
    phone_number: str
    address: str
    family_members_count: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
