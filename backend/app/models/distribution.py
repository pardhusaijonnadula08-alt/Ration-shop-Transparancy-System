"""SQLAlchemy ORM model for immutable ration distribution transactions."""

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.customer import Customer
    from app.models.inventory import InventoryItem
    from app.models.merchant import Merchant
    from app.models.ration_shop import RationShop


class DistributionTransaction(Base):
    """Immutable audit record of ration distributed to a customer from shop inventory."""

    __tablename__ = "distribution_transactions"
    __table_args__ = (
        CheckConstraint("quantity_distributed > 0", name="quantity_positive"),
        CheckConstraint("unit_price >= 0", name="unit_price_non_negative"),
        CheckConstraint("total_amount >= 0", name="total_amount_non_negative"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    shop_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("ration_shops.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    merchant_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("merchants.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    customer_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("customers.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    inventory_item_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("inventory_items.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    quantity_distributed: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )
    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )
    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )
    remarks: Mapped[str | None] = mapped_column(String(255), nullable=True)
    distributed_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        index=True,
    )

    ration_shop: Mapped["RationShop"] = relationship(
        "RationShop",
        back_populates="distribution_transactions",
    )
    merchant: Mapped["Merchant"] = relationship(
        "Merchant",
        back_populates="distribution_transactions",
    )
    customer: Mapped["Customer"] = relationship(
        "Customer",
        back_populates="distribution_transactions",
    )
    inventory_item: Mapped["InventoryItem"] = relationship(
        "InventoryItem",
        back_populates="distribution_transactions",
    )

    def __repr__(self) -> str:
        return (
            f"<DistributionTransaction(id={self.id}, shop_id={self.shop_id}, "
            f"customer_id={self.customer_id}, qty={self.quantity_distributed})>"
        )
