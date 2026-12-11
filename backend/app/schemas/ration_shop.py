"""Pydantic schemas for Ration Shop management endpoints."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from app.schemas.common import PhoneField, PincodeField, ShopCodeField, _strip_text

ShopNameField = Annotated[
    str,
    BeforeValidator(_strip_text),
    Field(min_length=2, max_length=150, description="Ration shop display name"),
]
AddressField = Annotated[
    str,
    BeforeValidator(_strip_text),
    Field(min_length=5, max_length=255, description="Street address"),
]
RegionField = Annotated[
    str,
    BeforeValidator(_strip_text),
    Field(min_length=2, max_length=100, description="District or state name"),
]


class RationShopBase(BaseModel):
    """Shared fields for ration shop schemas."""

    shop_name: ShopNameField
    shop_code: ShopCodeField
    address: AddressField
    district: RegionField
    state: RegionField
    pincode: PincodeField
    contact_number: PhoneField


class RationShopCreate(RationShopBase):
    """Payload for an administrator to register a new ration shop."""


class RationShopUpdate(BaseModel):
    """Payload for updating ration shop details."""

    shop_name: ShopNameField | None = None
    shop_code: ShopCodeField | None = None
    address: AddressField | None = None
    district: RegionField | None = None
    state: RegionField | None = None
    pincode: PincodeField | None = None
    contact_number: PhoneField | None = None


class RationShopRead(RationShopBase):
    """Serialized ration shop returned by API responses."""

    id: int
    admin_id: int | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
