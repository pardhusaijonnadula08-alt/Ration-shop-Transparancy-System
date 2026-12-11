"""Pydantic schemas for Admin oversight dashboards and reporting endpoints."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel

from app.models.inventory import StockUnit
from app.schemas.common import PaginatedResponse
from app.schemas.distribution import DistributionDetailRead


class MerchantStatsSummary(BaseModel):
    total: int
    active: int
    inactive: int
    suspended: int


class CustomerStatsSummary(BaseModel):
    total: int
    active: int
    inactive: int


class UserStatsSummary(BaseModel):
    total: int
    active: int
    inactive: int


class DistributionStatsSummary(BaseModel):
    total_transactions: int
    total_quantity: Decimal
    total_amount: Decimal


class ShopDistributionSummary(BaseModel):
    shop_id: int
    shop_name: str
    shop_code: str
    transaction_count: int
    total_quantity: Decimal
    total_amount: Decimal


class DateDistributionSummary(BaseModel):
    distribution_date: date
    transaction_count: int
    total_quantity: Decimal
    total_amount: Decimal


class AdminDashboardResponse(BaseModel):
    """Aggregated oversight dashboard statistics scoped to the authenticated admin."""

    merchants: MerchantStatsSummary
    total_ration_shops: int
    active_assignments: int
    total_inventory_items: int
    low_stock_items: int
    customers: CustomerStatsSummary
    users: UserStatsSummary
    distributions: DistributionStatsSummary
    shop_wise_distributions: list[ShopDistributionSummary]
    recent_date_distributions: list[DateDistributionSummary]


class InventoryReportItem(BaseModel):
    id: int
    shop_id: int
    shop_name: str
    shop_code: str
    item_name: str
    unit: StockUnit
    quantity_available: Decimal
    price_per_unit: Decimal
    minimum_threshold: Decimal
    is_low_stock: bool
    updated_at: datetime


class DistributionReportResponse(BaseModel):
    """Paginated distribution records paired with shop-wise and date-wise aggregates."""

    records: PaginatedResponse[DistributionDetailRead]
    totals: DistributionStatsSummary
    shop_wise: list[ShopDistributionSummary]
    date_wise: list[DateDistributionSummary]


class ShopCustomerStatsItem(BaseModel):
    shop_id: int
    shop_name: str
    shop_code: str
    total_customers: int
    active_customers: int
    inactive_customers: int


class CustomerReportResponse(BaseModel):
    totals: CustomerStatsSummary
    by_shop: list[ShopCustomerStatsItem]
