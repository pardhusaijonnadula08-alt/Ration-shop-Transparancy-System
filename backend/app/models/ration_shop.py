"""SQLAlchemy ORM model for public distribution ration shops."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.admin import Admin
    from app.models.assignment import MerchantShopAssignment
    from app.models.customer import Customer
    from app.models.distribution import DistributionTransaction
    from app.models.inventory import InventoryItem


class RationShop(Base):
    """Registered ration shop managed by an administrator."""

    __tablename__ = "ration_shops"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    admin_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("admins.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    shop_name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    shop_code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    address: Mapped[str] = mapped_column(String(255), nullable=False)
    district: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    state: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    pincode: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    contact_number: Mapped[str] = mapped_column(String(20), nullable=False)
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

    admin: Mapped["Admin | None"] = relationship(
        "Admin",
        back_populates="managed_shops",
    )
    merchant_assignments: Mapped[list["MerchantShopAssignment"]] = relationship(
        "MerchantShopAssignment",
        back_populates="ration_shop",
        passive_deletes=True,
    )
    inventory_items: Mapped[list["InventoryItem"]] = relationship(
        "InventoryItem",
        back_populates="ration_shop",
        passive_deletes=True,
    )
    customers: Mapped[list["Customer"]] = relationship(
        "Customer",
        back_populates="ration_shop",
        passive_deletes=True,
    )
    distribution_transactions: Mapped[list["DistributionTransaction"]] = relationship(
        "DistributionTransaction",
        back_populates="ration_shop",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return f"<RationShop(id={self.id}, shop_code={self.shop_code!r})>"
