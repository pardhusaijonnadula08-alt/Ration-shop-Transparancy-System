"""Business logic service for atomic ration distribution and ledger deduction."""

from datetime import date, datetime, time
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.core.security import UserRole
from app.models.distribution import DistributionTransaction
from app.models.stock_ledger import InventoryStockMovement, StockMovementType
from app.schemas.distribution import DistributionCreate, DistributionDetailRead
from app.services.common import commit_or_handle_db_error
from app.services.customer_service import get_shop_customer
from app.services.stock_ledger_service import TWO_PLACES, lock_shop_inventory_item


def to_distribution_detail(tx: DistributionTransaction) -> DistributionDetailRead:
    """Serialize a distribution transaction with safe non-sensitive summaries."""
    return DistributionDetailRead(
        id=tx.id,
        shop_id=tx.shop_id,
        merchant_id=tx.merchant_id,
        customer_id=tx.customer_id,
        inventory_item_id=tx.inventory_item_id,
        quantity_distributed=tx.quantity_distributed,
        unit_price=tx.unit_price,
        total_amount=tx.total_amount,
        remarks=tx.remarks,
        distributed_at=tx.distributed_at,
        customer_name=tx.customer.head_of_family,
        ration_card_number=tx.customer.ration_card_number,
        item_name=tx.inventory_item.item_name,
        unit=tx.inventory_item.unit,
        merchant_name=tx.merchant.full_name,
    )


def get_shop_distribution(
    db: Session,
    shop_id: int,
    transaction_id: int,
) -> DistributionTransaction:
    """Retrieve a single distribution record belonging to `shop_id` or raise 404."""
    tx = db.scalar(
        select(DistributionTransaction)
        .options(
            joinedload(DistributionTransaction.customer),
            joinedload(DistributionTransaction.inventory_item),
            joinedload(DistributionTransaction.merchant),
        )
        .where(
            DistributionTransaction.id == transaction_id,
            DistributionTransaction.shop_id == shop_id,
        )
    )
    if tx is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Distribution transaction not found.",
        )
    return tx


def record_distribution(
    db: Session,
    *,
    shop_id: int,
    merchant_id: int,
    payload: DistributionCreate,
) -> DistributionTransaction:
    """Record ration distribution with row locking, Decimal math, and ledger entry."""
    customer = get_shop_customer(db, shop_id=shop_id, customer_id=payload.customer_id)
    if not customer.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot distribute ration to an inactive customer.",
        )

    item = lock_shop_inventory_item(
        db,
        shop_id=shop_id,
        item_id=payload.inventory_item_id,
    )

    available_stock = Decimal(item.quantity_available).quantize(TWO_PLACES)
    requested_qty = Decimal(payload.quantity_distributed).quantize(TWO_PLACES)

    if available_stock < requested_qty:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Insufficient stock for {item.item_name}. "
                f"Available: {available_stock}, Requested: {requested_qty}."
            ),
        )

    unit_price = Decimal(item.price_per_unit).quantize(TWO_PLACES)
    total_amount = (requested_qty * unit_price).quantize(TWO_PLACES)
    new_balance = (available_stock - requested_qty).quantize(TWO_PLACES)

    item.quantity_available = new_balance

    tx = DistributionTransaction(
        shop_id=shop_id,
        merchant_id=merchant_id,
        customer_id=customer.id,
        inventory_item_id=item.id,
        quantity_distributed=requested_qty,
        unit_price=unit_price,
        total_amount=total_amount,
        remarks=payload.remarks,
    )
    db.add(tx)
    db.flush()

    movement = InventoryStockMovement(
        shop_id=shop_id,
        inventory_item_id=item.id,
        movement_type=StockMovementType.DISTRIBUTION_DEDUCTION,
        quantity=requested_qty,
        balance_after=new_balance,
        distribution_transaction_id=tx.id,
        recorded_by_role=UserRole.MERCHANT,
        recorded_by_id=merchant_id,
        remarks=payload.remarks or f"Distributed to {customer.ration_card_number}",
    )
    db.add(movement)

    commit_or_handle_db_error(db)
    return get_shop_distribution(db, shop_id=shop_id, transaction_id=tx.id)


def list_shop_distributions(
    db: Session,
    shop_id: int,
    *,
    customer_id: int | None = None,
    inventory_item_id: int | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
    skip: int = 0,
    limit: int = 20,
) -> tuple[list[DistributionTransaction], int]:
    """List distribution history for `shop_id` with date and entity filters."""
    if from_date is not None and to_date is not None and from_date > to_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="from_date cannot be later than to_date.",
        )

    conditions = [DistributionTransaction.shop_id == shop_id]
    if customer_id is not None:
        conditions.append(DistributionTransaction.customer_id == customer_id)
    if inventory_item_id is not None:
        conditions.append(DistributionTransaction.inventory_item_id == inventory_item_id)
    if from_date is not None:
        conditions.append(
            DistributionTransaction.distributed_at >= datetime.combine(from_date, time.min)
        )
    if to_date is not None:
        conditions.append(
            DistributionTransaction.distributed_at <= datetime.combine(to_date, time.max)
        )

    total = (
        db.scalar(
            select(func.count())
            .select_from(DistributionTransaction)
            .where(*conditions)
        )
        or 0
    )
    items = list(
        db.scalars(
            select(DistributionTransaction)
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
    return items, total
