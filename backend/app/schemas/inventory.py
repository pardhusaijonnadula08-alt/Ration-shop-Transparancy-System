"""Pydantic schemas for ration shop inventory management."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, computed_field

from app.models.inventory import StockUnit
from app.schemas.common import _normalize_whitespace

ItemNameField = Annotated[
    str,
    BeforeValidator(_normalize_whitespace),
    Field(min_length=2, max_length=100, description="Commodity name (e.g., Rice, Wheat)"),
]
NonNegativeDecimal = Annotated[
    Decimal,
    Field(ge=Decimal("0.00"), max_digits=10, decimal_places=2),
]


class InventoryItemCreate(BaseModel):
    """Payload to add a new commodity stock item to an assigned ration shop."""

    model_config = ConfigDict(extra="forbid")

    item_name: ItemNameField
    unit: StockUnit
    quantity_available: NonNegativeDecimal
    price_per_unit: NonNegativeDecimal
    minimum_threshold: NonNegativeDecimal = Decimal("0.00")


class InventoryItemUpdate(BaseModel):
    """Payload to update item metadata (calculated stock cannot be overwritten directly)."""

    model_config = ConfigDict(extra="forbid")

    item_name: ItemNameField | None = None
    unit: StockUnit | None = None
    price_per_unit: NonNegativeDecimal | None = None
    minimum_threshold: NonNegativeDecimal | None = None


class InventoryItemRead(BaseModel):
    """Serialized inventory item returned by API responses."""

    id: int
    shop_id: int
    item_name: str
    unit: StockUnit
    quantity_available: Decimal
    price_per_unit: Decimal
    minimum_threshold: Decimal
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def is_low_stock(self) -> bool:
        """Flag indicating whether available stock is at or below threshold."""
        return self.quantity_available <= self.minimum_threshold
