"""SQLAlchemy ORM models for stock receipts and the automated inventory ledger."""

from datetime import date, datetime
from decimal import Decimal
from enum import Enum as PyEnum
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.security import UserRole
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.admin import Admin
    from app.models.distribution import DistributionTransaction
    from app.models.inventory import InventoryItem
    from app.models.ration_shop import RationShop


class StockMovementType(str, PyEnum):
    """Canonical inventory ledger movement types."""

    OPENING_STOCK = "OPENING_STOCK"
    STOCK_RECEIPT = "STOCK_RECEIPT"
    DISTRIBUTION_DEDUCTION = "DISTRIBUTION_DEDUCTION"
    POSITIVE_ADJUSTMENT = "POSITIVE_ADJUSTMENT"
    NEGATIVE_ADJUSTMENT = "NEGATIVE_ADJUSTMENT"


class StockReceipt(Base):
    """Administrator-recorded government/depot stock arrival for a ration shop item."""

    __tablename__ = "stock_receipts"
    __table_args__ = (
        CheckConstraint("quantity_received > 0", name="quantity_positive"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    shop_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("ration_shops.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    inventory_item_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("inventory_items.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    admin_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("admins.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    quantity_received: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    reference_number: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    received_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    remarks: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )

    ration_shop: Mapped["RationShop"] = relationship("RationShop")
    inventory_item: Mapped["InventoryItem"] = relationship("InventoryItem")
    admin: Mapped["Admin"] = relationship("Admin")
    ledger_entries: Mapped[list["InventoryStockMovement"]] = relationship(
        "InventoryStockMovement",
        back_populates="stock_receipt",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return (
            f"<StockReceipt(id={self.id}, ref={self.reference_number!r}, "
            f"qty={self.quantity_received})>"
        )


class InventoryStockMovement(Base):
    """Append-only stock ledger recording every inventory balance change."""

    __tablename__ = "inventory_stock_movements"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint("balance_after >= 0", name="balance_non_negative"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    shop_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("ration_shops.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    inventory_item_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("inventory_items.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    movement_type: Mapped[StockMovementType] = mapped_column(
        Enum(StockMovementType, name="stock_movement_type_enum"),
        nullable=False,
        index=True,
    )
    quantity: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    balance_after: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    stock_receipt_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("stock_receipts.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    distribution_transaction_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("distribution_transactions.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    recorded_by_role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="ledger_actor_role_enum"),
        nullable=False,
    )
    recorded_by_id: Mapped[int] = mapped_column(Integer, nullable=False)
    remarks: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        index=True,
    )

    ration_shop: Mapped["RationShop"] = relationship("RationShop")
    inventory_item: Mapped["InventoryItem"] = relationship("InventoryItem")
    stock_receipt: Mapped["StockReceipt | None"] = relationship(
        "StockReceipt",
        back_populates="ledger_entries",
    )
    distribution_transaction: Mapped["DistributionTransaction | None"] = relationship(
        "DistributionTransaction"
    )

    def __repr__(self) -> str:
        return (
            f"<InventoryStockMovement(id={self.id}, item_id={self.inventory_item_id}, "
            f"type={self.movement_type.value!r}, qty={self.quantity}, after={self.balance_after})>"
        )
