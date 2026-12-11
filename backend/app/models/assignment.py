"""SQLAlchemy ORM model for merchant-to-shop assignments."""

from datetime import datetime
from enum import Enum as PyEnum
from typing import TYPE_CHECKING

from sqlalchemy import (
    Computed,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    SmallInteger,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.merchant import Merchant
    from app.models.ration_shop import RationShop


class AssignmentStatus(str, PyEnum):
    """Allowed states for a merchant-shop assignment."""

    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"


class MerchantShopAssignment(Base):
    """Associates merchants with ration shops while preventing duplicate active links."""

    __tablename__ = "merchant_shop_assignments"
    __table_args__ = (
        # MySQL treats NULL values as distinct in UNIQUE indexes, so storing 1 for
        # ACTIVE rows and NULL for INACTIVE rows prevents duplicate active links
        # while preserving historical inactive assignment records.
        UniqueConstraint(
            "merchant_id",
            "shop_id",
            "active_guard",
            name="uq_merchant_shop_active_assignment",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    merchant_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("merchants.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    shop_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("ration_shops.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
    assignment_status: Mapped[AssignmentStatus] = mapped_column(
        Enum(AssignmentStatus, name="assignment_status_enum"),
        nullable=False,
        default=AssignmentStatus.ACTIVE,
        server_default=AssignmentStatus.ACTIVE.value,
        index=True,
    )
    active_guard: Mapped[int | None] = mapped_column(
        SmallInteger,
        Computed(
            "CASE WHEN assignment_status = 'ACTIVE' THEN 1 ELSE NULL END",
            persisted=True,
        ),
        nullable=True,
    )

    merchant: Mapped["Merchant"] = relationship(
        "Merchant",
        back_populates="shop_assignments",
    )
    ration_shop: Mapped["RationShop"] = relationship(
        "RationShop",
        back_populates="merchant_assignments",
    )

    def __repr__(self) -> str:
        return (
            f"<MerchantShopAssignment(id={self.id}, merchant_id={self.merchant_id}, "
            f"shop_id={self.shop_id}, status={self.assignment_status.value!r})>"
        )
