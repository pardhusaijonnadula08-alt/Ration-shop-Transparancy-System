"""SQLAlchemy ORM model for ration shop inventory items."""

from datetime import datetime
from decimal import Decimal
from enum import Enum as PyEnum
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.distribution import DistributionTransaction
    from app.models.ration_shop import RationShop


class StockUnit(str, PyEnum):
    """Supported measurement units for ration commodities."""

    KG = "KG"
    LITRE = "LITRE"
    UNIT = "UNIT"


class InventoryItem(Base):
    """Commodity stock item tracked per ration shop."""

    __tablename__ = "inventory_items"
    __table_args__ = (
        UniqueConstraint("shop_id", "item_name", name="uq_inventory_items_shop_id_item_name"),
        CheckConstraint("quantity_available >= 0", name="quantity_non_negative"),
        CheckConstraint("price_per_unit >= 0", name="price_non_negative"),
        CheckConstraint("minimum_threshold >= 0", name="threshold_non_negative"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    shop_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("ration_shops.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    item_name: Mapped[str] = mapped_column(String(100), nullable=False)
    unit: Mapped[StockUnit] = mapped_column(
        Enum(StockUnit, name="stock_unit_enum"),
        nullable=False,
    )
    quantity_available: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )
    price_per_unit: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )
    minimum_threshold: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default=text("0.00"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    ration_shop: Mapped["RationShop"] = relationship(
        "RationShop",
        back_populates="inventory_items",
    )
    distribution_transactions: Mapped[list["DistributionTransaction"]] = relationship(
        "DistributionTransaction",
        back_populates="inventory_item",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return (
            f"<InventoryItem(id={self.id}, shop_id={self.shop_id}, "
            f"item_name={self.item_name!r}, qty={self.quantity_available})>"
        )
