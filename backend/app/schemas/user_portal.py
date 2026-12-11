"""Pydantic schemas for authenticated User read-only shop and commodity portal."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel

from app.models.inventory import StockUnit


class PublicRationShopRead(BaseModel):
    """Safe ration shop metadata visible to registered portal users (omits admin/merchant PII)."""

    id: int
    shop_name: str
    shop_code: str
    address: str
    district: str
    state: str
    pincode: str
    contact_number: str
    has_active_merchant: bool
    created_at: datetime


class PublicInventoryItemRead(BaseModel):
    """Read-only commodity availability and price derived from the backend stock ledger."""

    id: int
    shop_id: int
    shop_name: str
    shop_code: str
    item_name: str
    unit: StockUnit
    available_stock: Decimal
    price_per_unit: Decimal
    is_available: bool
    updated_at: datetime


class PublicShopDetailResponse(BaseModel):
    """Detailed shop overview paired with its ledger-computed commodity availability and prices."""

    shop: PublicRationShopRead
    commodities: list[PublicInventoryItemRead]


class PublicShopStockSummary(BaseModel):
    """Per-shop commodity count and available stock rollup for the User Dashboard."""

    shop_id: int
    shop_name: str
    shop_code: str
    district: str
    state: str
    has_active_merchant: bool
    commodity_count: int
    total_stock_quantity: Decimal


class UserDashboardResponse(BaseModel):
    """Simplified read-only summary metrics for the User Dashboard."""

    total_shops: int
    active_shops: int
    total_commodities: int
    in_stock_commodities: int
    shop_stock_summary: list[PublicShopStockSummary]
    featured_commodities: list[PublicInventoryItemRead]
