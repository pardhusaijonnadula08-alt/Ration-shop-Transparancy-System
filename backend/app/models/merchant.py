"""SQLAlchemy ORM model for ration shop merchants."""

from datetime import datetime
from enum import Enum as PyEnum
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.admin import Admin
    from app.models.assignment import MerchantShopAssignment
    from app.models.distribution import DistributionTransaction


class AccountStatus(str, PyEnum):
    """Allowed lifecycle states for a merchant account."""

    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    SUSPENDED = "SUSPENDED"


class Merchant(Base):
    """Merchant user account managed by an administrator and assigned to shops."""

    __tablename__ = "merchants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    admin_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("admins.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    phone_number: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    account_status: Mapped[AccountStatus] = mapped_column(
        Enum(AccountStatus, name="merchant_account_status"),
        nullable=False,
        default=AccountStatus.ACTIVE,
        server_default=AccountStatus.ACTIVE.value,
        index=True,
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

    admin: Mapped["Admin | None"] = relationship(
        "Admin",
        back_populates="managed_merchants",
    )
    shop_assignments: Mapped[list["MerchantShopAssignment"]] = relationship(
        "MerchantShopAssignment",
        back_populates="merchant",
        passive_deletes=True,
    )
    distribution_transactions: Mapped[list["DistributionTransaction"]] = relationship(
        "DistributionTransaction",
        back_populates="merchant",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return f"<Merchant(id={self.id}, email={self.email!r}, status={self.account_status.value!r})>"
