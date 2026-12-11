"""Business logic service for merchant assigned shops and shop-scoped inventory."""

from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import UserRole
from app.models.assignment import AssignmentStatus, MerchantShopAssignment
from app.models.inventory import InventoryItem
from app.models.ration_shop import RationShop
from app.models.stock_ledger import InventoryStockMovement
from app.schemas.inventory import InventoryItemCreate, InventoryItemUpdate
from app.services.common import commit_or_handle_db_error, escape_like_pattern
from app.services.stock_ledger_service import record_opening_stock_movement


def list_assigned_shops(
    db: Session,
    merchant_id: int,
) -> list[RationShop]:
    """Return ration shops where the merchant holds an ACTIVE assignment."""
    return list(
        db.scalars(
            select(RationShop)
            .join(MerchantShopAssignment, MerchantShopAssignment.shop_id == RationShop.id)
            .where(
                MerchantShopAssignment.merchant_id == merchant_id,
                MerchantShopAssignment.assignment_status == AssignmentStatus.ACTIVE,
            )
            .order_by(RationShop.id.asc())
        ).all()
    )


def get_shop_inventory_item(
    db: Session,
    shop_id: int,
    item_id: int,
) -> InventoryItem:
    """Retrieve a single inventory item belonging to `shop_id` or raise 404."""
    item = db.scalar(
        select(InventoryItem).where(
            InventoryItem.id == item_id,
            InventoryItem.shop_id == shop_id,
        )
    )
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inventory item not found.",
        )
    return item


def create_inventory_item(
    db: Session,
    *,
    shop_id: int,
    actor_id: int,
    payload: InventoryItemCreate,
) -> InventoryItem:
    """Create a commodity item in a shop and record OPENING_STOCK if > 0."""
    duplicate = db.scalar(
        select(InventoryItem.id).where(
            InventoryItem.shop_id == shop_id,
            func.lower(InventoryItem.item_name) == payload.item_name.lower(),
        )
    )
    if duplicate is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This commodity already exists in the ration shop inventory.",
        )

    item = InventoryItem(
        shop_id=shop_id,
        item_name=payload.item_name,
        unit=payload.unit,
        quantity_available=payload.quantity_available,
        price_per_unit=payload.price_per_unit,
        minimum_threshold=payload.minimum_threshold,
    )
    db.add(item)
    db.flush()

    if item.quantity_available > Decimal("0.00"):
        record_opening_stock_movement(
            db,
            item=item,
            actor_role=UserRole.MERCHANT,
            actor_id=actor_id,
        )

    commit_or_handle_db_error(
        db,
        conflict_detail="This commodity already exists in the ration shop inventory.",
    )
    db.refresh(item)
    return item


def list_shop_inventory(
    db: Session,
    shop_id: int,
    *,
    low_stock_only: bool = False,
    search: str | None = None,
    skip: int = 0,
    limit: int = 20,
) -> tuple[list[InventoryItem], int]:
    """List inventory items for a ration shop with optional low-stock and name filters."""
    conditions = [InventoryItem.shop_id == shop_id]

    if low_stock_only:
        conditions.append(InventoryItem.quantity_available <= InventoryItem.minimum_threshold)

    if search and search.strip():
        escaped = f"%{escape_like_pattern(search.strip())}%"
        conditions.append(InventoryItem.item_name.ilike(escaped, escape="\\"))

    total = db.scalar(select(func.count()).select_from(InventoryItem).where(*conditions)) or 0
    items = list(
        db.scalars(
            select(InventoryItem)
            .where(*conditions)
            .order_by(InventoryItem.item_name.asc())
            .offset(skip)
            .limit(limit)
        ).all()
    )
    return items, total


def update_inventory_item(
    db: Session,
    *,
    shop_id: int,
    item_id: int,
    payload: InventoryItemUpdate,
) -> InventoryItem:
    """Update item metadata (name, unit, price, threshold) without overwriting stock."""
    item = get_shop_inventory_item(db, shop_id=shop_id, item_id=item_id)
    updates = payload.model_dump(exclude_unset=True)

    if "item_name" in updates and updates["item_name"].lower() != item.item_name.lower():
        duplicate = db.scalar(
            select(InventoryItem.id).where(
                InventoryItem.shop_id == shop_id,
                func.lower(InventoryItem.item_name) == updates["item_name"].lower(),
                InventoryItem.id != item.id,
            )
        )
        if duplicate is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This commodity already exists in the ration shop inventory.",
            )

    for field_name, value in updates.items():
        if value is not None:
            setattr(item, field_name, value)

    db.add(item)
    commit_or_handle_db_error(
        db,
        conflict_detail="This commodity already exists in the ration shop inventory.",
    )
    db.refresh(item)
    return item


def list_item_movements(
    db: Session,
    *,
    shop_id: int,
    item_id: int,
    skip: int = 0,
    limit: int = 20,
) -> tuple[list[InventoryStockMovement], int]:
    """List chronological ledger entries for a shop's inventory item."""
    get_shop_inventory_item(db, shop_id=shop_id, item_id=item_id)
    conditions = [
        InventoryStockMovement.shop_id == shop_id,
        InventoryStockMovement.inventory_item_id == item_id,
    ]
    total = (
        db.scalar(
            select(func.count()).select_from(InventoryStockMovement).where(*conditions)
        )
        or 0
    )
    items = list(
        db.scalars(
            select(InventoryStockMovement)
            .where(*conditions)
            .order_by(InventoryStockMovement.id.desc())
            .offset(skip)
            .limit(limit)
        ).all()
    )
    return items, total
