"""Administrator endpoints for stock receipts, adjustments, and ledger reconciliation."""

from fastapi import APIRouter, Depends, Path, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_admin
from app.db.session import get_db
from app.models.admin import Admin
from app.schemas.stock_ledger import (
    StockAdjustmentCreate,
    StockLedgerSummaryRead,
    StockMovementRead,
    StockReceiptCreate,
    StockReceiptRead,
)
from app.services import inventory_service, shop_service, stock_ledger_service

router = APIRouter(
    prefix="/admin/shops/{shop_id}/inventory/{item_id}",
    tags=["Admin - Stock Management"],
)


@router.post(
    "/receipts",
    response_model=StockReceiptRead,
    status_code=status.HTTP_201_CREATED,
    summary="Record a physical stock receipt for a ration shop commodity",
)
def create_stock_receipt_endpoint(
    payload: StockReceiptCreate,
    shop_id: int = Path(gt=0),
    item_id: int = Path(gt=0),
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> StockReceiptRead:
    """Record incoming stock verified by an admin and update inventory + ledger atomically."""
    receipt = stock_ledger_service.record_stock_receipt(
        db=db,
        admin_id=current_admin.id,
        shop_id=shop_id,
        item_id=item_id,
        payload=payload,
    )
    return StockReceiptRead.model_validate(receipt)


@router.post(
    "/adjustments",
    response_model=StockMovementRead,
    status_code=status.HTTP_201_CREATED,
    summary="Record a positive or negative stock adjustment",
)
def create_stock_adjustment_endpoint(
    payload: StockAdjustmentCreate,
    shop_id: int = Path(gt=0),
    item_id: int = Path(gt=0),
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> StockMovementRead:
    """Record an audited stock adjustment without permitting negative balances."""
    movement = stock_ledger_service.record_stock_adjustment(
        db=db,
        admin_id=current_admin.id,
        shop_id=shop_id,
        item_id=item_id,
        payload=payload,
    )
    return StockMovementRead.model_validate(movement)


@router.get(
    "/ledger",
    response_model=StockLedgerSummaryRead,
    status_code=status.HTTP_200_OK,
    summary="Inspect ledger balance breakdown and reconciliation status",
)
def get_admin_ledger_summary_endpoint(
    shop_id: int = Path(gt=0),
    item_id: int = Path(gt=0),
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> StockLedgerSummaryRead:
    """Return calculated ledger breakdown for an owned shop's inventory item."""
    shop = shop_service.get_owned_shop(db=db, admin_id=current_admin.id, shop_id=shop_id)
    item = inventory_service.get_shop_inventory_item(db=db, shop_id=shop.id, item_id=item_id)
    return stock_ledger_service.compute_ledger_summary(db=db, item=item)
