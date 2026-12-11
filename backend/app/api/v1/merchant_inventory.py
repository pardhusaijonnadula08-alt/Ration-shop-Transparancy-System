"""Merchant inventory endpoints scoped to an actively assigned ration shop."""

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_merchant, get_merchant_assigned_shop
from app.db.session import get_db
from app.models.merchant import Merchant
from app.models.ration_shop import RationShop
from app.schemas.common import PaginatedResponse
from app.schemas.inventory import (
    InventoryItemCreate,
    InventoryItemRead,
    InventoryItemUpdate,
)
from app.schemas.stock_ledger import StockLedgerSummaryRead, StockMovementRead
from app.services import inventory_service, stock_ledger_service

router = APIRouter(
    prefix="/merchant/shops/{shop_id}/inventory",
    tags=["Merchant - Inventory"],
)


@router.post(
    "",
    response_model=InventoryItemRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add inventory commodity to an assigned shop",
)
def create_inventory_item_endpoint(
    payload: InventoryItemCreate,
    assigned_shop: RationShop = Depends(get_merchant_assigned_shop),
    current_merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
) -> InventoryItemRead:
    """Create a new commodity in the assigned shop and record opening stock in the ledger."""
    item = inventory_service.create_inventory_item(
        db=db,
        shop_id=assigned_shop.id,
        actor_id=current_merchant.id,
        payload=payload,
    )
    return InventoryItemRead.model_validate(item)


@router.get(
    "",
    response_model=PaginatedResponse[InventoryItemRead],
    status_code=status.HTTP_200_OK,
    summary="List shop inventory items",
)
def list_inventory_endpoint(
    low_stock_only: bool = Query(default=False, description="Show only low-stock items"),
    search: str | None = Query(default=None, max_length=100, description="Search by item name"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    assigned_shop: RationShop = Depends(get_merchant_assigned_shop),
    db: Session = Depends(get_db),
) -> PaginatedResponse[InventoryItemRead]:
    """List stock items for an assigned ration shop."""
    items, total = inventory_service.list_shop_inventory(
        db=db,
        shop_id=assigned_shop.id,
        low_stock_only=low_stock_only,
        search=search,
        skip=skip,
        limit=limit,
    )
    return PaginatedResponse[InventoryItemRead](
        items=[InventoryItemRead.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/low-stock",
    response_model=PaginatedResponse[InventoryItemRead],
    status_code=status.HTTP_200_OK,
    summary="List low-stock items for an assigned shop",
)
def list_low_stock_endpoint(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    assigned_shop: RationShop = Depends(get_merchant_assigned_shop),
    db: Session = Depends(get_db),
) -> PaginatedResponse[InventoryItemRead]:
    """Return items where available stock is at or below minimum_threshold."""
    items, total = inventory_service.list_shop_inventory(
        db=db,
        shop_id=assigned_shop.id,
        low_stock_only=True,
        skip=skip,
        limit=limit,
    )
    return PaginatedResponse[InventoryItemRead](
        items=[InventoryItemRead.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{item_id}",
    response_model=InventoryItemRead,
    status_code=status.HTTP_200_OK,
    summary="Get inventory item details",
)
def get_inventory_item_endpoint(
    item_id: int = Path(gt=0),
    assigned_shop: RationShop = Depends(get_merchant_assigned_shop),
    db: Session = Depends(get_db),
) -> InventoryItemRead:
    """Retrieve a single commodity item scoped to the assigned ration shop."""
    item = inventory_service.get_shop_inventory_item(
        db=db,
        shop_id=assigned_shop.id,
        item_id=item_id,
    )
    return InventoryItemRead.model_validate(item)


@router.patch(
    "/{item_id}",
    response_model=InventoryItemRead,
    status_code=status.HTTP_200_OK,
    summary="Update inventory item metadata",
)
def update_inventory_item_endpoint(
    payload: InventoryItemUpdate,
    item_id: int = Path(gt=0),
    assigned_shop: RationShop = Depends(get_merchant_assigned_shop),
    db: Session = Depends(get_db),
) -> InventoryItemRead:
    """Update item name, unit, price_per_unit, or minimum_threshold (stock balance is ledger-managed)."""
    item = inventory_service.update_inventory_item(
        db=db,
        shop_id=assigned_shop.id,
        item_id=item_id,
        payload=payload,
    )
    return InventoryItemRead.model_validate(item)


@router.get(
    "/{item_id}/ledger",
    response_model=StockLedgerSummaryRead,
    status_code=status.HTTP_200_OK,
    summary="Get automated stock ledger reconciliation summary",
)
def get_inventory_ledger_summary_endpoint(
    item_id: int = Path(gt=0),
    assigned_shop: RationShop = Depends(get_merchant_assigned_shop),
    db: Session = Depends(get_db),
) -> StockLedgerSummaryRead:
    """Compute stock formula breakdown from the ledger and verify balance reconciliation."""
    item = inventory_service.get_shop_inventory_item(
        db=db,
        shop_id=assigned_shop.id,
        item_id=item_id,
    )
    return stock_ledger_service.compute_ledger_summary(db=db, item=item)


@router.get(
    "/{item_id}/movements",
    response_model=PaginatedResponse[StockMovementRead],
    status_code=status.HTTP_200_OK,
    summary="List stock movements for an inventory item",
)
def list_inventory_movements_endpoint(
    item_id: int = Path(gt=0),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    assigned_shop: RationShop = Depends(get_merchant_assigned_shop),
    db: Session = Depends(get_db),
) -> PaginatedResponse[StockMovementRead]:
    """List chronological ledger entries for a commodity in the assigned shop."""
    items, total = inventory_service.list_item_movements(
        db=db,
        shop_id=assigned_shop.id,
        item_id=item_id,
        skip=skip,
        limit=limit,
    )
    return PaginatedResponse[StockMovementRead](
        items=[StockMovementRead.model_validate(mov) for mov in items],
        total=total,
        skip=skip,
        limit=limit,
    )
