"""Business logic service for administrator-managed ration shops."""

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.ration_shop import RationShop
from app.schemas.ration_shop import RationShopCreate, RationShopUpdate
from app.services.common import commit_or_handle_db_error, escape_like_pattern


def get_owned_shop(db: Session, admin_id: int, shop_id: int) -> RationShop:
    """Retrieve a ration shop owned by the specified administrator or raise 404."""
    shop = db.scalar(
        select(RationShop).where(
            RationShop.id == shop_id,
            RationShop.admin_id == admin_id,
        )
    )
    if shop is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ration shop not found.",
        )
    return shop


def create_shop(db: Session, admin_id: int, payload: RationShopCreate) -> RationShop:
    """Register a new ration shop owned by the authenticated administrator."""
    existing = db.scalar(
        select(RationShop.id).where(RationShop.shop_code == payload.shop_code)
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A ration shop with this shop code already exists.",
        )

    shop = RationShop(
        admin_id=admin_id,
        shop_name=payload.shop_name,
        shop_code=payload.shop_code,
        address=payload.address,
        district=payload.district,
        state=payload.state,
        pincode=payload.pincode,
        contact_number=payload.contact_number,
    )
    db.add(shop)
    commit_or_handle_db_error(
        db,
        conflict_detail="A ration shop with this shop code already exists.",
    )
    db.refresh(shop)
    return shop


def list_shops(
    db: Session,
    admin_id: int,
    *,
    district: str | None = None,
    state: str | None = None,
    pincode: str | None = None,
    search: str | None = None,
    skip: int = 0,
    limit: int = 20,
) -> tuple[list[RationShop], int]:
    """List ration shops owned by the authenticated administrator with optional filters."""
    conditions = [RationShop.admin_id == admin_id]

    if district and district.strip():
        conditions.append(func.lower(RationShop.district) == district.strip().lower())

    if state and state.strip():
        conditions.append(func.lower(RationShop.state) == state.strip().lower())

    if pincode and pincode.strip():
        conditions.append(RationShop.pincode == pincode.strip())

    if search and search.strip():
        escaped = f"%{escape_like_pattern(search.strip())}%"
        conditions.append(
            or_(
                RationShop.shop_name.ilike(escaped, escape="\\"),
                RationShop.shop_code.ilike(escaped, escape="\\"),
                RationShop.address.ilike(escaped, escape="\\"),
                RationShop.district.ilike(escaped, escape="\\"),
            )
        )

    total = db.scalar(select(func.count()).select_from(RationShop).where(*conditions)) or 0
    items = list(
        db.scalars(
            select(RationShop)
            .where(*conditions)
            .order_by(RationShop.id.desc())
            .offset(skip)
            .limit(limit)
        ).all()
    )
    return items, total


def update_shop(
    db: Session,
    admin_id: int,
    shop_id: int,
    payload: RationShopUpdate,
) -> RationShop:
    """Update ration shop details owned by the authenticated administrator."""
    shop = get_owned_shop(db, admin_id=admin_id, shop_id=shop_id)
    updates = payload.model_dump(exclude_unset=True)

    if "shop_code" in updates and updates["shop_code"] != shop.shop_code:
        duplicate = db.scalar(
            select(RationShop.id).where(
                RationShop.shop_code == updates["shop_code"],
                RationShop.id != shop.id,
            )
        )
        if duplicate is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A ration shop with this shop code already exists.",
            )

    for field_name, value in updates.items():
        if value is not None:
            setattr(shop, field_name, value)

    db.add(shop)
    commit_or_handle_db_error(
        db,
        conflict_detail="A ration shop with this shop code already exists.",
    )
    db.refresh(shop)
    return shop
