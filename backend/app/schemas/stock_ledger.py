"""Pydantic schemas for stock receipts, adjustments, and the stock movement ledger."""

from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from app.core.security import UserRole
from app.models.inventory import StockUnit
from app.models.stock_ledger import StockMovementType
from app.schemas.common import _normalize_code
from app.schemas.distribution import RemarksField

ReferenceNumberField = Annotated[
    str,
    BeforeValidator(_normalize_code),
    Field(
        min_length=3,
        max_length=80,
        pattern=r"^[A-Z0-9_/-]+$",
        description="Unique receipt reference number (e.g., FCI-2026-001)",
    ),
]


class AdjustmentDirection(str, Enum):
    """Allowed stock adjustment types."""

    POSITIVE = "POSITIVE_ADJUSTMENT"
    NEGATIVE = "NEGATIVE_ADJUSTMENT"


class StockReceiptCreate(BaseModel):
    """Payload for an administrator to record a physical stock receipt for a shop item."""

    model_config = ConfigDict(extra="forbid")

    quantity_received: Decimal = Field(
        gt=Decimal("0.00"),
        max_digits=10,
        decimal_places=2,
        description="Positive quantity received",
    )
    reference_number: ReferenceNumberField
    received_date: date
    remarks: RemarksField = None


class StockReceiptRead(BaseModel):
    """Serialized stock receipt returned by API responses."""

    id: int
    shop_id: int
    inventory_item_id: int
    admin_id: int
    quantity_received: Decimal
    reference_number: str
    received_date: date
    remarks: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StockReceiptDetailRead(StockReceiptRead):
    """Stock receipt enriched with shop and commodity names."""

    shop_name: str
    shop_code: str
    item_name: str
    unit: StockUnit


class StockAdjustmentCreate(BaseModel):
    """Payload for an administrator to record a positive or negative stock adjustment."""

    model_config = ConfigDict(extra="forbid")

    adjustment_type: AdjustmentDirection
    quantity: Decimal = Field(
        gt=Decimal("0.00"),
        max_digits=10,
        decimal_places=2,
        description="Positive adjustment magnitude",
    )
    remarks: str = Field(
        min_length=3,
        max_length=255,
        description="Required audit reason for stock adjustment",
    )


class StockMovementRead(BaseModel):
    """Serialized inventory stock ledger entry."""

    id: int
    shop_id: int
    inventory_item_id: int
    movement_type: StockMovementType
    quantity: Decimal
    balance_after: Decimal
    stock_receipt_id: int | None = None
    distribution_transaction_id: int | None = None
    recorded_by_role: UserRole
    recorded_by_id: int
    remarks: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StockMovementDetailRead(StockMovementRead):
    """Stock movement ledger entry enriched with shop and item metadata."""

    shop_name: str
    shop_code: str
    item_name: str
    unit: StockUnit


class StockLedgerSummaryRead(BaseModel):
    """Breakdown of automated stock calculation from the movement ledger."""

    inventory_item_id: int
    shop_id: int
    item_name: str
    unit: StockUnit
    opening_stock: Decimal
    stock_received: Decimal
    positive_adjustments: Decimal
    distributed_stock: Decimal
    negative_adjustments: Decimal
    ledger_available_stock: Decimal
    cached_available_stock: Decimal
    minimum_threshold: Decimal
    is_low_stock: bool
    is_reconciled: bool
