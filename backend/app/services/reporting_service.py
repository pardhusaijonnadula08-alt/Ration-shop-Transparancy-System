"""Read-only aggregation and oversight reporting service for administrators."""

from datetime import date, datetime, time
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.assignment import AssignmentStatus, MerchantShopAssignment
from app.models.customer import Customer
from app.models.distribution import DistributionTransaction
from app.models.inventory import InventoryItem
from app.models.merchant import AccountStatus, Merchant
from app.models.ration_shop import RationShop
from app.models.stock_ledger import (
    InventoryStockMovement,
    StockMovementType,
    StockReceipt,
)
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.reports import (
    AdminDashboardResponse,
    CustomerReportResponse,
    CustomerStatsSummary,
    DateDistributionSummary,
    DistributionReportResponse,
    DistributionStatsSummary,
    InventoryReportItem,
    MerchantStatsSummary,
    ShopCustomerStatsItem,
    ShopDistributionSummary,
    UserStatsSummary,
)
from app.schemas.stock_ledger import StockMovementDetailRead, StockReceiptDetailRead
from app.services.common import escape_like_pattern
from app.services.distribution_service import to_distribution_detail
from app.services.shop_service import get_owned_shop
from app.services.stock_ledger_service import TWO_PLACES


def _validate_date_range(from_date: date | None, to_date: date | None) -> None:
    if from_date is not None and to_date is not None and from_date > to_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="from_date cannot be later than to_date.",
        )


def _validate_optional_owned_shop(
    db: Session,
    admin_id: int,
    shop_id: int | None,
) -> None:
    if shop_id is not None:
        get_owned_shop(db, admin_id=admin_id, shop_id=shop_id)


def _query_shop_wise_distributions(
    db: Session,
    conditions: list,
) -> list[ShopDistributionSummary]:
    rows = db.execute(
        select(
            RationShop.id.label("shop_id"),
            RationShop.shop_name,
            RationShop.shop_code,
            func.count(DistributionTransaction.id).label("tx_count"),
            func.coalesce(func.sum(DistributionTransaction.quantity_distributed), 0).label(
                "total_qty"
            ),
            func.coalesce(func.sum(DistributionTransaction.total_amount), 0).label(
                "total_amt"
            ),
        )
        .join(RationShop, DistributionTransaction.shop_id == RationShop.id)
        .where(*conditions)
        .group_by(RationShop.id, RationShop.shop_name, RationShop.shop_code)
        .order_by(func.sum(DistributionTransaction.total_amount).desc(), RationShop.id.asc())
    ).all()

    return [
        ShopDistributionSummary(
            shop_id=row.shop_id,
            shop_name=row.shop_name,
            shop_code=row.shop_code,
            transaction_count=int(row.tx_count),
            total_quantity=Decimal(row.total_qty).quantize(TWO_PLACES),
            total_amount=Decimal(row.total_amt).quantize(TWO_PLACES),
        )
        for row in rows
    ]


def _query_date_wise_distributions(
    db: Session,
    conditions: list,
    *,
    limit: int | None = None,
) -> list[DateDistributionSummary]:
    dist_date_col = func.date(DistributionTransaction.distributed_at).label("dist_date")
    stmt = (
        select(
            dist_date_col,
            func.count(DistributionTransaction.id).label("tx_count"),
            func.coalesce(func.sum(DistributionTransaction.quantity_distributed), 0).label(
                "total_qty"
            ),
            func.coalesce(func.sum(DistributionTransaction.total_amount), 0).label(
                "total_amt"
            ),
        )
        .join(RationShop, DistributionTransaction.shop_id == RationShop.id)
        .where(*conditions)
        .group_by(dist_date_col)
        .order_by(dist_date_col.desc())
    )
    if limit is not None:
        stmt = stmt.limit(limit)

    rows = db.execute(stmt).all()
    results: list[DateDistributionSummary] = []
    for row in rows:
        parsed_date = (
            row.dist_date
            if isinstance(row.dist_date, date)
            else date.fromisoformat(str(row.dist_date))
        )
        results.append(
            DateDistributionSummary(
                distribution_date=parsed_date,
                transaction_count=int(row.tx_count),
                total_quantity=Decimal(row.total_qty).quantize(TWO_PLACES),
                total_amount=Decimal(row.total_amt).quantize(TWO_PLACES),
            )
        )
    return results


def get_admin_dashboard(db: Session, admin_id: int) -> AdminDashboardResponse:
    """Compute aggregated dashboard metrics strictly for the authenticated admin."""
    merchant_row = db.execute(
        select(
            func.count(Merchant.id).label("total"),
            func.coalesce(
                func.sum(case((Merchant.account_status == AccountStatus.ACTIVE, 1), else_=0)),
                0,
            ).label("active"),
            func.coalesce(
                func.sum(case((Merchant.account_status == AccountStatus.INACTIVE, 1), else_=0)),
                0,
            ).label("inactive"),
            func.coalesce(
                func.sum(case((Merchant.account_status == AccountStatus.SUSPENDED, 1), else_=0)),
                0,
            ).label("suspended"),
        ).where(Merchant.admin_id == admin_id)
    ).one()

    total_shops = (
        db.scalar(
            select(func.count())
            .select_from(RationShop)
            .where(RationShop.admin_id == admin_id)
        )
        or 0
    )

    active_assignments = (
        db.scalar(
            select(func.count())
            .select_from(MerchantShopAssignment)
            .join(Merchant, MerchantShopAssignment.merchant_id == Merchant.id)
            .join(RationShop, MerchantShopAssignment.shop_id == RationShop.id)
            .where(
                Merchant.admin_id == admin_id,
                RationShop.admin_id == admin_id,
                MerchantShopAssignment.assignment_status == AssignmentStatus.ACTIVE,
            )
        )
        or 0
    )

    inv_row = db.execute(
        select(
            func.count(InventoryItem.id).label("total"),
            func.coalesce(
                func.sum(
                    case(
                        (
                            InventoryItem.quantity_available <= InventoryItem.minimum_threshold,
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("low_stock"),
        )
        .join(RationShop, InventoryItem.shop_id == RationShop.id)
        .where(RationShop.admin_id == admin_id)
    ).one()

    cust_row = db.execute(
        select(
            func.count(Customer.id).label("total"),
            func.coalesce(func.sum(case((Customer.is_active.is_(True), 1), else_=0)), 0).label(
                "active"
            ),
            func.coalesce(func.sum(case((Customer.is_active.is_(False), 1), else_=0)), 0).label(
                "inactive"
            ),
        )
        .join(RationShop, Customer.shop_id == RationShop.id)
        .where(RationShop.admin_id == admin_id)
    ).one()

    user_row = db.execute(
        select(
            func.count(User.id).label("total"),
            func.coalesce(func.sum(case((User.is_active.is_(True), 1), else_=0)), 0).label(
                "active"
            ),
            func.coalesce(func.sum(case((User.is_active.is_(False), 1), else_=0)), 0).label(
                "inactive"
            ),
        )
    ).one()

    dist_row = db.execute(
        select(
            func.count(DistributionTransaction.id).label("total_tx"),
            func.coalesce(func.sum(DistributionTransaction.quantity_distributed), 0).label(
                "total_qty"
            ),
            func.coalesce(func.sum(DistributionTransaction.total_amount), 0).label("total_amt"),
        )
        .join(RationShop, DistributionTransaction.shop_id == RationShop.id)
        .where(RationShop.admin_id == admin_id)
    ).one()

    dist_conditions = [RationShop.admin_id == admin_id]
    return AdminDashboardResponse(
        merchants=MerchantStatsSummary(
            total=int(merchant_row.total),
            active=int(merchant_row.active),
            inactive=int(merchant_row.inactive),
            suspended=int(merchant_row.suspended),
        ),
        total_ration_shops=int(total_shops),
        active_assignments=int(active_assignments),
        total_inventory_items=int(inv_row.total),
        low_stock_items=int(inv_row.low_stock),
        customers=CustomerStatsSummary(
            total=int(cust_row.total),
            active=int(cust_row.active),
            inactive=int(cust_row.inactive),
        ),
        users=UserStatsSummary(
            total=int(user_row.total),
            active=int(user_row.active),
            inactive=int(user_row.inactive),
        ),
        distributions=DistributionStatsSummary(
            total_transactions=int(dist_row.total_tx),
            total_quantity=Decimal(dist_row.total_qty).quantize(TWO_PLACES),
            total_amount=Decimal(dist_row.total_amt).quantize(TWO_PLACES),
        ),
        shop_wise_distributions=_query_shop_wise_distributions(db, dist_conditions),
        recent_date_distributions=_query_date_wise_distributions(
            db, dist_conditions, limit=14
        ),
    )


def get_inventory_report(
    db: Session,
    admin_id: int,
    *,
    shop_id: int | None = None,
    low_stock_only: bool = False,
    search: str | None = None,
    skip: int = 0,
    limit: int = 20,
) -> PaginatedResponse[InventoryReportItem]:
    """Return paginated inventory overview across the admin's owned ration shops."""
    _validate_optional_owned_shop(db, admin_id, shop_id)
    conditions = [RationShop.admin_id == admin_id]

    if shop_id is not None:
        conditions.append(InventoryItem.shop_id == shop_id)
    if low_stock_only:
        conditions.append(InventoryItem.quantity_available <= InventoryItem.minimum_threshold)
    if search and search.strip():
        escaped = f"%{escape_like_pattern(search.strip())}%"
        conditions.append(
            or_(
                InventoryItem.item_name.ilike(escaped, escape="\\"),
                RationShop.shop_name.ilike(escaped, escape="\\"),
                RationShop.shop_code.ilike(escaped, escape="\\"),
            )
        )

    total = (
        db.scalar(
            select(func.count())
            .select_from(InventoryItem)
            .join(RationShop, InventoryItem.shop_id == RationShop.id)
            .where(*conditions)
        )
        or 0
    )
    rows = db.execute(
        select(InventoryItem, RationShop.shop_name, RationShop.shop_code)
        .join(RationShop, InventoryItem.shop_id == RationShop.id)
        .where(*conditions)
        .order_by(RationShop.id.asc(), InventoryItem.item_name.asc())
        .offset(skip)
        .limit(limit)
    ).all()

    items = [
        InventoryReportItem(
            id=item.id,
            shop_id=item.shop_id,
            shop_name=shop_name,
            shop_code=shop_code,
            item_name=item.item_name,
            unit=item.unit,
            quantity_available=item.quantity_available,
            price_per_unit=item.price_per_unit,
            minimum_threshold=item.minimum_threshold,
            is_low_stock=item.quantity_available <= item.minimum_threshold,
            updated_at=item.updated_at,
        )
        for item, shop_name, shop_code in rows
    ]
    return PaginatedResponse[InventoryReportItem](
        items=items,
        total=int(total),
        skip=skip,
        limit=limit,
    )


def get_stock_receipts_report(
    db: Session,
    admin_id: int,
    *,
    shop_id: int | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
    skip: int = 0,
    limit: int = 20,
) -> PaginatedResponse[StockReceiptDetailRead]:
    """Return paginated stock receipt history scoped to the admin's owned shops."""
    _validate_date_range(from_date, to_date)
    _validate_optional_owned_shop(db, admin_id, shop_id)

    conditions = [RationShop.admin_id == admin_id]
    if shop_id is not None:
        conditions.append(StockReceipt.shop_id == shop_id)
    if from_date is not None:
        conditions.append(StockReceipt.received_date >= from_date)
    if to_date is not None:
        conditions.append(StockReceipt.received_date <= to_date)

    total = (
        db.scalar(
            select(func.count())
            .select_from(StockReceipt)
            .join(RationShop, StockReceipt.shop_id == RationShop.id)
            .where(*conditions)
        )
        or 0
    )
    rows = db.execute(
        select(
            StockReceipt,
            RationShop.shop_name,
            RationShop.shop_code,
            InventoryItem.item_name,
            InventoryItem.unit,
        )
        .join(RationShop, StockReceipt.shop_id == RationShop.id)
        .join(InventoryItem, StockReceipt.inventory_item_id == InventoryItem.id)
        .where(*conditions)
        .order_by(StockReceipt.id.desc())
        .offset(skip)
        .limit(limit)
    ).all()

    items = [
        StockReceiptDetailRead(
            id=receipt.id,
            shop_id=receipt.shop_id,
            inventory_item_id=receipt.inventory_item_id,
            admin_id=receipt.admin_id,
            quantity_received=receipt.quantity_received,
            reference_number=receipt.reference_number,
            received_date=receipt.received_date,
            remarks=receipt.remarks,
            created_at=receipt.created_at,
            shop_name=shop_name,
            shop_code=shop_code,
            item_name=item_name,
            unit=unit,
        )
        for receipt, shop_name, shop_code, item_name, unit in rows
    ]
    return PaginatedResponse[StockReceiptDetailRead](
        items=items,
        total=int(total),
        skip=skip,
        limit=limit,
    )


def get_stock_movements_report(
    db: Session,
    admin_id: int,
    *,
    shop_id: int | None = None,
    inventory_item_id: int | None = None,
    movement_type: StockMovementType | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
    skip: int = 0,
    limit: int = 20,
) -> PaginatedResponse[StockMovementDetailRead]:
    """Return paginated inventory stock ledger movements scoped to the admin's shops."""
    _validate_date_range(from_date, to_date)
    _validate_optional_owned_shop(db, admin_id, shop_id)

    conditions = [RationShop.admin_id == admin_id]
    if shop_id is not None:
        conditions.append(InventoryStockMovement.shop_id == shop_id)
    if inventory_item_id is not None:
        conditions.append(InventoryStockMovement.inventory_item_id == inventory_item_id)
    if movement_type is not None:
        conditions.append(InventoryStockMovement.movement_type == movement_type)
    if from_date is not None:
        conditions.append(
            InventoryStockMovement.created_at >= datetime.combine(from_date, time.min)
        )
    if to_date is not None:
        conditions.append(
            InventoryStockMovement.created_at <= datetime.combine(to_date, time.max)
        )

    total = (
        db.scalar(
            select(func.count())
            .select_from(InventoryStockMovement)
            .join(RationShop, InventoryStockMovement.shop_id == RationShop.id)
            .where(*conditions)
        )
        or 0
    )
    rows = db.execute(
        select(
            InventoryStockMovement,
            RationShop.shop_name,
            RationShop.shop_code,
            InventoryItem.item_name,
            InventoryItem.unit,
        )
        .join(RationShop, InventoryStockMovement.shop_id == RationShop.id)
        .join(InventoryItem, InventoryStockMovement.inventory_item_id == InventoryItem.id)
        .where(*conditions)
        .order_by(InventoryStockMovement.id.desc())
        .offset(skip)
        .limit(limit)
    ).all()

    items = [
        StockMovementDetailRead(
            id=mov.id,
            shop_id=mov.shop_id,
            inventory_item_id=mov.inventory_item_id,
            movement_type=mov.movement_type,
            quantity=mov.quantity,
            balance_after=mov.balance_after,
            stock_receipt_id=mov.stock_receipt_id,
            distribution_transaction_id=mov.distribution_transaction_id,
            recorded_by_role=mov.recorded_by_role,
            recorded_by_id=mov.recorded_by_id,
            remarks=mov.remarks,
            created_at=mov.created_at,
            shop_name=shop_name,
            shop_code=shop_code,
            item_name=item_name,
            unit=unit,
        )
        for mov, shop_name, shop_code, item_name, unit in rows
    ]
    return PaginatedResponse[StockMovementDetailRead](
        items=items,
        total=int(total),
        skip=skip,
        limit=limit,
    )


def get_distributions_report(
    db: Session,
    admin_id: int,
    *,
    shop_id: int | None = None,
    merchant_id: int | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
    skip: int = 0,
    limit: int = 20,
) -> DistributionReportResponse:
    """Return distribution history plus shop-wise and date-wise aggregates."""
    _validate_date_range(from_date, to_date)
    _validate_optional_owned_shop(db, admin_id, shop_id)

    conditions = [RationShop.admin_id == admin_id]
    if shop_id is not None:
        conditions.append(DistributionTransaction.shop_id == shop_id)
    if merchant_id is not None:
        conditions.append(DistributionTransaction.merchant_id == merchant_id)
    if from_date is not None:
        conditions.append(
            DistributionTransaction.distributed_at >= datetime.combine(from_date, time.min)
        )
    if to_date is not None:
        conditions.append(
            DistributionTransaction.distributed_at <= datetime.combine(to_date, time.max)
        )

    agg = db.execute(
        select(
            func.count(DistributionTransaction.id).label("total_tx"),
            func.coalesce(func.sum(DistributionTransaction.quantity_distributed), 0).label(
                "total_qty"
            ),
            func.coalesce(func.sum(DistributionTransaction.total_amount), 0).label("total_amt"),
        )
        .join(RationShop, DistributionTransaction.shop_id == RationShop.id)
        .where(*conditions)
    ).one()

    records = list(
        db.scalars(
            select(DistributionTransaction)
            .join(RationShop, DistributionTransaction.shop_id == RationShop.id)
            .options(
                joinedload(DistributionTransaction.customer),
                joinedload(DistributionTransaction.inventory_item),
                joinedload(DistributionTransaction.merchant),
            )
            .where(*conditions)
            .order_by(DistributionTransaction.id.desc())
            .offset(skip)
            .limit(limit)
        ).all()
    )

    return DistributionReportResponse(
        records=PaginatedResponse(
            items=[to_distribution_detail(item) for item in records],
            total=int(agg.total_tx),
            skip=skip,
            limit=limit,
        ),
        totals=DistributionStatsSummary(
            total_transactions=int(agg.total_tx),
            total_quantity=Decimal(agg.total_qty).quantize(TWO_PLACES),
            total_amount=Decimal(agg.total_amt).quantize(TWO_PLACES),
        ),
        shop_wise=_query_shop_wise_distributions(db, conditions),
        date_wise=_query_date_wise_distributions(db, conditions),
    )


def get_customers_report(
    db: Session,
    admin_id: int,
    *,
    shop_id: int | None = None,
) -> CustomerReportResponse:
    """Return aggregated shop-wise customer counts without exposing personal details."""
    _validate_optional_owned_shop(db, admin_id, shop_id)
    conditions = [RationShop.admin_id == admin_id]
    if shop_id is not None:
        conditions.append(RationShop.id == shop_id)

    rows = db.execute(
        select(
            RationShop.id.label("shop_id"),
            RationShop.shop_name,
            RationShop.shop_code,
            func.count(Customer.id).label("total"),
            func.coalesce(func.sum(case((Customer.is_active.is_(True), 1), else_=0)), 0).label(
                "active"
            ),
            func.coalesce(func.sum(case((Customer.is_active.is_(False), 1), else_=0)), 0).label(
                "inactive"
            ),
        )
        .outerjoin(Customer, Customer.shop_id == RationShop.id)
        .where(*conditions)
        .group_by(RationShop.id, RationShop.shop_name, RationShop.shop_code)
        .order_by(RationShop.id.asc())
    ).all()

    by_shop = [
        ShopCustomerStatsItem(
            shop_id=row.shop_id,
            shop_name=row.shop_name,
            shop_code=row.shop_code,
            total_customers=int(row.total),
            active_customers=int(row.active),
            inactive_customers=int(row.inactive),
        )
        for row in rows
    ]
    return CustomerReportResponse(
        totals=CustomerStatsSummary(
            total=sum(item.total_customers for item in by_shop),
            active=sum(item.active_customers for item in by_shop),
            inactive=sum(item.inactive_customers for item in by_shop),
        ),
        by_shop=by_shop,
    )
