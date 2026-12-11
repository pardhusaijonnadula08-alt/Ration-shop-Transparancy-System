"""Pydantic schemas for ration distribution transactions."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field
from typing import Annotated

from app.models.inventory import StockUnit


def _clean_optional_remarks(value: object) -> object:
    if isinstance(value, str):
        cleaned = value.strip()
        return cleaned if cleaned else None
    return value


RemarksText = Annotated[
    str,
    Field(max_length=255, description="Optional remarks text"),
]

RemarksField = Annotated[
    RemarksText | None,
    BeforeValidator(_clean_optional_remarks),
    Field(default=None, description="Optional distribution notes"),
]


class DistributionCreate(BaseModel):
    """Payload to record a ration distribution; prices and totals are computed server-side."""

    model_config = ConfigDict(extra="forbid")

    customer_id: int = Field(gt=0)
    inventory_item_id: int = Field(gt=0)
    quantity_distributed: Decimal = Field(
        gt=Decimal("0.00"),
        max_digits=10,
        decimal_places=2,
        description="Positive quantity distributed",
    )
    remarks: RemarksField = None


class DistributionRead(BaseModel):
    """Serialized distribution transaction record."""

    id: int
    shop_id: int
    merchant_id: int
    customer_id: int
    inventory_item_id: int
    quantity_distributed: Decimal
    unit_price: Decimal
    total_amount: Decimal
    remarks: str | None = None
    distributed_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DistributionDetailRead(DistributionRead):
    """Distribution record enriched with safe commodity and ration card summaries."""

    customer_name: str
    ration_card_number: str
    item_name: str
    unit: StockUnit
    merchant_name: str
