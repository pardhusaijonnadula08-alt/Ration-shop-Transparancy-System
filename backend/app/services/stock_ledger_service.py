"""Automated stock ledger service for receipts, adjustments, locking, and reconciliation."""

from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.core.security import UserRole
from app.models.inventory import InventoryItem
from app.models.stock_ledger import (
    InventoryStockMovement,
    StockMovementType,
    StockReceipt,
)
from app.schemas.stock_ledger import (
    AdjustmentDirection,
    StockAdjustmentCreate,
    StockLedgerSummaryRead,
    StockReceiptCreate,
)
from app.services.common import commit_or_handle_db_error
from app.services.shop_service import get_owned_shop

TWO_PLACES = Decimal("0.01")


def lock_shop_inventory_item(
    db: Session,
    shop_id: int,
    item_id: int,
) -> InventoryItem:
    """Select an inventory item scoped to `shop_id` using row-level locking (`FOR UPDATE`)."""
    stmt = (
        select(InventoryItem)
        .where(
            InventoryItem.id == item_id,
            InventoryItem.shop_id == shop_id,
        )
        .with_for_update()
    )
    item = db.scalar(stmt)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inventory item not found in this ration shop.",
        )
    return item


def record_opening_stock_movement(
    db: Session,
    *,
    item: InventoryItem,
    actor_role: UserRole,
    actor_id: int,
    remarks: str | None = "Initial opening stock",
) -> InventoryStockMovement:
    """Append an OPENING_STOCK ledger entry within the caller's open transaction."""
    movement = InventoryStockMovement(
        shop_id=item.shop_id,
        inventory_item_id=item.id,
        movement_type=StockMovementType.OPENING_STOCK,
        quantity=item.quantity_available,
        balance_after=item.quantity_available,
        recorded_by_role=actor_role,
        recorded_by_id=actor_id,
        remarks=remarks,
    )
    db.add(movement)
    return movement


def compute_ledger_summary(db: Session, item: InventoryItem) -> StockLedgerSummaryRead:
    """Aggregate ledger movements and reconcile against the item's stored balance."""
    sums = db.execute(
        select(
            func.coalesce(
                func.sum(
                    case(
                        (
                            InventoryStockMovement.movement_type == StockMovementType.OPENING_STOCK,
                            InventoryStockMovement.quantity,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("opening_stock"),
            func.coalesce(
                func.sum(
                    case(
                        (
                            InventoryStockMovement.movement_type == StockMovementType.STOCK_RECEIPT,
                            InventoryStockMovement.quantity,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("stock_received"),
            func.coalesce(
                func.sum(
                    case(
                        (
                            InventoryStockMovement.movement_type
                            == StockMovementType.POSITIVE_ADJUSTMENT,
                            InventoryStockMovement.quantity,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("positive_adjustments"),
            func.coalesce(
                func.sum(
                    case(
                        (
                            InventoryStockMovement.movement_type
                            == StockMovementType.DISTRIBUTION_DEDUCTION,
                            InventoryStockMovement.quantity,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("distributed_stock"),
            func.coalesce(
                func.sum(
                    case(
                        (
                            InventoryStockMovement.movement_type
                            == StockMovementType.NEGATIVE_ADJUSTMENT,
                            InventoryStockMovement.quantity,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("negative_adjustments"),
        ).where(InventoryStockMovement.inventory_item_id == item.id)
    ).one()

    opening = Decimal(sums.opening_stock).quantize(TWO_PLACES)
    received = Decimal(sums.stock_received).quantize(TWO_PLACES)
    pos_adj = Decimal(sums.positive_adjustments).quantize(TWO_PLACES)
    distributed = Decimal(sums.distributed_stock).quantize(TWO_PLACES)
    neg_adj = Decimal(sums.negative_adjustments).quantize(TWO_PLACES)
    ledger_balance = (opening + received + pos_adj - distributed - neg_adj).quantize(TWO_PLACES)
    cached_balance = Decimal(item.quantity_available).quantize(TWO_PLACES)

    return StockLedgerSummaryRead(
        inventory_item_id=item.id,
        shop_id=item.shop_id,
        item_name=item.item_name,
        unit=item.unit,
        opening_stock=opening,
        stock_received=received,
        positive_adjustments=pos_adj,
        distributed_stock=distributed,
        negative_adjustments=neg_adj,
        ledger_available_stock=ledger_balance,
        cached_available_stock=cached_balance,
        minimum_threshold=Decimal(item.minimum_threshold).quantize(TWO_PLACES),
        is_low_stock=cached_balance <= Decimal(item.minimum_threshold),
        is_reconciled=ledger_balance == cached_balance,
    )


def record_stock_receipt(
    db: Session,
    *,
    admin_id: int,
    shop_id: int,
    item_id: int,
    payload: StockReceiptCreate,
) -> StockReceipt:
    """Record an admin-verified stock receipt, update item stock, and append ledger entry."""
    shop = get_owned_shop(db, admin_id=admin_id, shop_id=shop_id)

    duplicate_ref = db.scalar(
        select(StockReceipt.id).where(
            StockReceipt.reference_number == payload.reference_number
        )
    )
    if duplicate_ref is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A stock receipt with this reference number already exists.",
        )

    item = lock_shop_inventory_item(db, shop_id=shop.id, item_id=item_id)

    receipt = StockReceipt(
        shop_id=shop.id,
        inventory_item_id=item.id,
        admin_id=admin_id,
        quantity_received=payload.quantity_received,
        reference_number=payload.reference_number,
        received_date=payload.received_date,
        remarks=payload.remarks,
    )
    db.add(receipt)
    db.flush()

    new_balance = (Decimal(item.quantity_available) + payload.quantity_received).quantize(TWO_PLACES)
    item.quantity_available = new_balance

    movement = InventoryStockMovement(
        shop_id=shop.id,
        inventory_item_id=item.id,
        movement_type=StockMovementType.STOCK_RECEIPT,
        quantity=payload.quantity_received,
        balance_after=new_balance,
        stock_receipt_id=receipt.id,
        recorded_by_role=UserRole.ADMIN,
        recorded_by_id=admin_id,
        remarks=payload.remarks or f"Stock receipt {payload.reference_number}",
    )
    db.add(movement)
    commit_or_handle_db_error(
        db,
        conflict_detail="A stock receipt with this reference number already exists.",
    )
    db.refresh(receipt)
    return receipt


def record_stock_adjustment(
    db: Session,
    *,
    admin_id: int,
    shop_id: int,
    item_id: int,
    payload: StockAdjustmentCreate,
) -> InventoryStockMovement:
    """Record a positive or negative stock adjustment with row-level locking and ledger audit."""
    shop = get_owned_shop(db, admin_id=admin_id, shop_id=shop_id)
    item = lock_shop_inventory_item(db, shop_id=shop.id, item_id=item_id)

    current_balance = Decimal(item.quantity_available).quantize(TWO_PLACES)
    if payload.adjustment_type == AdjustmentDirection.POSITIVE:
        movement_type = StockMovementType.POSITIVE_ADJUSTMENT
        new_balance = (current_balance + payload.quantity).quantize(TWO_PLACES)
    else:
        movement_type = StockMovementType.NEGATIVE_ADJUSTMENT
        if current_balance < payload.quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Negative adjustment exceeds available stock.",
            )
        new_balance = (current_balance - payload.quantity).quantize(TWO_PLACES)

    item.quantity_available = new_balance
    movement = InventoryStockMovement(
        shop_id=shop.id,
        inventory_item_id=item.id,
        movement_type=movement_type,
        quantity=payload.quantity,
        balance_after=new_balance,
        recorded_by_role=UserRole.ADMIN,
        recorded_by_id=admin_id,
        remarks=payload.remarks.strip(),
    )
    db.add(movement)
    commit_or_handle_db_error(db)
    db.refresh(movement)
    return movement
