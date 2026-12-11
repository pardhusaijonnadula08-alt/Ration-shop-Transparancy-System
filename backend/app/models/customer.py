"""SQLAlchemy ORM model for ration shop beneficiary customers."""

from datetime import datetime
from enum import Enum as PyEnum
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.distribution import DistributionTransaction
    from app.models.ration_shop import RationShop


class RationCardType(str, PyEnum):
    """Standard ration card categories."""

    AAY = "AAY"
    PHH = "PHH"
    NPHH = "NPHH"
    OTHER = "OTHER"


class Customer(Base):
    """Beneficiary household registered under a specific ration shop."""

    __tablename__ = "customers"
    __table_args__ = (
        CheckConstraint("family_members_count >= 1", name="family_members_positive"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    shop_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("ration_shops.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    ration_card_number: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        unique=True,
    )
    card_type: Mapped[RationCardType] = mapped_column(
        Enum(RationCardType, name="ration_card_type_enum"),
        nullable=False,
        default=RationCardType.PHH,
        server_default=RationCardType.PHH.value,
    )
    head_of_family: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    phone_number: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    address: Mapped[str] = mapped_column(String(255), nullable=False)
    family_members_count: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("1"),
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

    ration_shop: Mapped["RationShop"] = relationship(
        "RationShop",
        back_populates="customers",
    )
    distribution_transactions: Mapped[list["DistributionTransaction"]] = relationship(
        "DistributionTransaction",
        back_populates="customer",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return (
            f"<Customer(id={self.id}, shop_id={self.shop_id}, "
            f"card={self.ration_card_number!r}, active={self.is_active})>"
        )
