"""SQLAlchemy ORM models exported for metadata registration and Alembic discovery."""

from app.models.admin import Admin
from app.models.assignment import AssignmentStatus, MerchantShopAssignment
from app.models.customer import Customer, RationCardType
from app.models.distribution import DistributionTransaction
from app.models.inventory import InventoryItem, StockUnit
from app.models.merchant import AccountStatus, Merchant
from app.models.ration_shop import RationShop
from app.models.stock_ledger import (
    InventoryStockMovement,
    StockMovementType,
    StockReceipt,
)
from app.models.user import User

__all__ = [
    "AccountStatus",
    "Admin",
    "AssignmentStatus",
    "Customer",
    "DistributionTransaction",
    "InventoryItem",
    "InventoryStockMovement",
    "Merchant",
    "MerchantShopAssignment",
    "RationCardType",
    "RationShop",
    "StockMovementType",
    "StockReceipt",
    "StockUnit",
    "User",
]
