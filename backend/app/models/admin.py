"""SQLAlchemy ORM model for system administrators."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.merchant import Merchant
    from app.models.ration_shop import RationShop


class Admin(Base):
    """Administrator account capable of managing merchants and ration shops."""

    __tablename__ = "admins"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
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

    # One admin can manage multiple merchants and multiple ration shops
    managed_merchants: Mapped[list["Merchant"]] = relationship(
        "Merchant",
        back_populates="admin",
        passive_deletes=True,
    )
    managed_shops: Mapped[list["RationShop"]] = relationship(
        "RationShop",
        back_populates="admin",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return f"<Admin(id={self.id}, email={self.email!r})>"
