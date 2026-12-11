"""Read-only shop and commodity availability service for USER accounts."""

from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import case, exists, func, or_, select
from sqlalchemy.orm import Session

from app.models.assignment import AssignmentStatus, MerchantShopAssignment
from app.models.inventory import InventoryItem
from app.models.merchant import AccountStatus, Merchant
from app.models.ration_shop import RationShop
from app.models.stock_ledger import InventoryStockMovement, StockMovementType
from app.schemas.common import PaginatedResponse
from app.schemas.user_portal import (
    PublicInventoryItemRead,
    PublicRationShopRead,
    PublicShopDetailResponse,
    PublicShopStockSummary,
    UserDashboardResponse,
)
from app.services.common import escape_like_pattern
from app.services.stock_ledger_service import TWO_PLACES


def _active_assignment_exists_clause():
    return exists(
        select(MerchantShopAssignment.id)
        .join(Merchant, MerchantShopAssignment.merchant_id == Merchant.id)
        .where(
            MerchantShopAssignment.shop_id == RationShop.id,
            MerchantShopAssignment.assignment_status == AssignmentStatus.ACTIVE,
            Merchant.account_status == AccountStatus.ACTIVE,
        )
    )


def _compute_ledger_balances(
    db: Session,
    item_ids: list[int],
) -> dict[int, tuple[int, Decimal]]:
    """Aggregate ledger movements in one query to compute authoritative available stock."""
    if not item_ids:
        return {}

    rows = db.execute(
        select(
            InventoryStockMovement.inventory_item_id,
            func.count(InventoryStockMovement.id).label("mov_count"),
            func.coalesce(
                func.sum(
                    case(
                        (
                            InventoryStockMovement.movement_type.in_(
                                [
                                    StockMovementType.OPENING_STOCK,
                                    StockMovementType.STOCK_RECEIPT,
                                    StockMovementType.POSITIVE_ADJUSTMENT,
                                ]
                            ),
                            InventoryStockMovement.quantity,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("inbound_qty"),
            func.coalesce(
                func.sum(
                    case(
                        (
                            InventoryStockMovement.movement_type.in_(
                                [
                                    StockMovementType.DISTRIBUTION_DEDUCTION,
                                    StockMovementType.NEGATIVE_ADJUSTMENT,
                                ]
                            ),
                            InventoryStockMovement.quantity,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("outbound_qty"),
        )
        .where(InventoryStockMovement.inventory_item_id.in_(item_ids))
        .group_by(InventoryStockMovement.inventory_item_id)
    ).all()

    result: dict[int, tuple[int, Decimal]] = {}
    for row in rows:
        inbound = Decimal(row.inbound_qty).quantize(TWO_PLACES)
        outbound = Decimal(row.outbound_qty).quantize(TWO_PLACES)
        balance = max(Decimal("0.00"), (inbound - outbound).quantize(TWO_PLACES))
        result[row.inventory_item_id] = (int(row.mov_count), balance)
    return result


def _to_public_inventory_item(
    item: InventoryItem,
    shop_name: str,
    shop_code: str,
    ledger_map: dict[int, tuple[int, Decimal]],
) -> PublicInventoryItemRead:
    ledger = ledger_map.get(item.id)
    if ledger and ledger[0] > 0:
        available = ledger[1]
    else:
        available = Decimal(item.quantity_available).quantize(TWO_PLACES)

    return PublicInventoryItemRead(
        id=item.id,
        shop_id=item.shop_id,
        shop_name=shop_name,
        shop_code=shop_code,
        item_name=item.item_name,
        unit=item.unit,
        available_stock=available,
        price_per_unit=Decimal(item.price_per_unit).quantize(TWO_PLACES),
        is_available=available > Decimal("0.00"),
        updated_at=item.updated_at,
    )


def list_public_shops(
    db: Session,
    *,
    search: str | None = None,
    district: str | None = None,
    state: str | None = None,
    pincode: str | None = None,
    active_only: bool = False,
    skip: int = 0,
    limit: int = 20,
) -> PaginatedResponse[PublicRationShopRead]:
    """List registered ration shops and their active assignment status for portal users."""
    active_expr = _active_assignment_exists_clause()
    conditions = []

    if active_only:
        conditions.append(active_expr)
    if district and district.strip():
        conditions.append(RationShop.district.ilike(district.strip()))
    if state and state.strip():
        conditions.append(RationShop.state.ilike(state.strip()))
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
    rows = db.execute(
        select(RationShop, active_expr.label("has_active_merchant"))
        .where(*conditions)
        .order_by(RationShop.id.asc())
        .offset(skip)
        .limit(limit)
    ).all()

    items = [
        PublicRationShopRead(
            id=shop.id,
            shop_name=shop.shop_name,
            shop_code=shop.shop_code,
            address=shop.address,
            district=shop.district,
            state=shop.state,
            pincode=shop.pincode,
            contact_number=shop.contact_number,
            has_active_merchant=bool(has_active_merchant),
            created_at=shop.created_at,
        )
        for shop, has_active_merchant in rows
    ]
    return PaginatedResponse[PublicRationShopRead](
        items=items,
        total=int(total),
        skip=skip,
        limit=limit,
    )


def get_public_shop(db: Session, shop_id: int) -> PublicRationShopRead:
    """Fetch public details for a single registered ration shop or raise 404."""
    active_expr = _active_assignment_exists_clause()
    row = db.execute(
        select(RationShop, active_expr.label("has_active_merchant")).where(
            RationShop.id == shop_id
        )
    ).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ration shop not found.",
        )
    shop, has_active_merchant = row
    return PublicRationShopRead(
        id=shop.id,
        shop_name=shop.shop_name,
        shop_code=shop.shop_code,
        address=shop.address,
        district=shop.district,
        state=shop.state,
        pincode=shop.pincode,
        contact_number=shop.contact_number,
        has_active_merchant=bool(has_active_merchant),
        created_at=shop.created_at,
    )


def list_public_commodities(
    db: Session,
    *,
    shop_id: int | None = None,
    search: str | None = None,
    in_stock_only: bool = False,
    skip: int = 0,
    limit: int = 20,
) -> PaginatedResponse[PublicInventoryItemRead]:
    """List ledger-calculated commodity availability and prices across shops."""
    if shop_id is not None:
        get_public_shop(db, shop_id)

    conditions = []
    if shop_id is not None:
        conditions.append(InventoryItem.shop_id == shop_id)
    if search and search.strip():
        escaped = f"%{escape_like_pattern(search.strip())}%"
        conditions.append(
            or_(
                InventoryItem.item_name.ilike(escaped, escape="\\"),
                RationShop.shop_name.ilike(escaped, escape="\\"),
                RationShop.shop_code.ilike(escaped, escape="\\"),
            )
        )

    rows = db.execute(
        select(InventoryItem, RationShop.shop_name, RationShop.shop_code)
        .join(RationShop, InventoryItem.shop_id == RationShop.id)
        .where(*conditions)
        .order_by(RationShop.id.asc(), InventoryItem.item_name.asc())
    ).all()

    ledger_map = _compute_ledger_balances(db, [item.id for item, _, _ in rows])
    all_items = [
        _to_public_inventory_item(item, shop_name, shop_code, ledger_map)
        for item, shop_name, shop_code in rows
    ]
    if in_stock_only:
        all_items = [entry for entry in all_items if entry.is_available]

    total = len(all_items)
    sliced = all_items[skip : skip + limit]
    return PaginatedResponse[PublicInventoryItemRead](
        items=sliced,
        total=total,
        skip=skip,
        limit=limit,
    )


def get_public_shop_detail(db: Session, shop_id: int) -> PublicShopDetailResponse:
    """Return public shop metadata and its ledger-computed commodities and prices."""
    shop = get_public_shop(db, shop_id)
    commodities_page = list_public_commodities(db, shop_id=shop_id, skip=0, limit=100)
    return PublicShopDetailResponse(
        shop=shop,
        commodities=commodities_page.items,
    )


def get_user_dashboard(db: Session) -> UserDashboardResponse:
    """Aggregate simplified public shop counts and ledger-calculated commodity availability."""
    shops_page = list_public_shops(db, skip=0, limit=500)
    commodities_page = list_public_commodities(db, skip=0, limit=1000)

    total_shops = shops_page.total
    active_shops = sum(1 for s in shops_page.items if s.has_active_merchant)

    by_shop_items: dict[int, list[PublicInventoryItemRead]] = {}
    for entry in commodities_page.items:
        by_shop_items.setdefault(entry.shop_id, []).append(entry)

    shop_stock_summary: list[PublicShopStockSummary] = []
    for shop in shops_page.items:
        entries = by_shop_items.get(shop.id, [])
        shop_stock_summary.append(
            PublicShopStockSummary(
                shop_id=shop.id,
                shop_name=shop.shop_name,
                shop_code=shop.shop_code,
                district=shop.district,
                state=shop.state,
                has_active_merchant=shop.has_active_merchant,
                commodity_count=len(entries),
                total_stock_quantity=sum(
                    (e.available_stock for e in entries),
                    Decimal("0.00"),
                ).quantize(TWO_PLACES),
            )
        )

    in_stock_count = sum(1 for item in commodities_page.items if item.is_available)

    return UserDashboardResponse(
        total_shops=total_shops,
        active_shops=active_shops,
        total_commodities=commodities_page.total,
        in_stock_commodities=in_stock_count,
        shop_stock_summary=shop_stock_summary,
        featured_commodities=commodities_page.items[:10],
    )
