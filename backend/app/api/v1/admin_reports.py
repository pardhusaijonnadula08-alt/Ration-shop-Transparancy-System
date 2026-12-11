"""Administrator read-only oversight dashboard and reporting endpoints."""

from datetime import date

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_admin
from app.db.session import get_db
from app.models.admin import Admin
from app.models.stock_ledger import StockMovementType
from app.schemas.common import PaginatedResponse
from app.schemas.reports import (
    AdminDashboardResponse,
    CustomerReportResponse,
    DistributionReportResponse,
    InventoryReportItem,
)
from app.schemas.stock_ledger import StockMovementDetailRead, StockReceiptDetailRead
from app.services import reporting_service

router = APIRouter(prefix="/admin", tags=["Admin - Oversight & Reports"])


@router.get(
    "/dashboard",
    response_model=AdminDashboardResponse,
    status_code=status.HTTP_200_OK,
    summary="Get aggregated administrator dashboard summary",
)
def get_admin_dashboard_endpoint(
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> AdminDashboardResponse:
    """Return aggregated merchant, shop, inventory, customer, and distribution metrics."""
    return reporting_service.get_admin_dashboard(db=db, admin_id=current_admin.id)


@router.get(
    "/reports/inventory",
    response_model=PaginatedResponse[InventoryReportItem],
    status_code=status.HTTP_200_OK,
    summary="Get inventory availability report across owned shops",
)
def get_inventory_report_endpoint(
    shop_id: int | None = Query(default=None, gt=0),
    low_stock_only: bool = Query(default=False),
    search: str | None = Query(default=None, max_length=120),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> PaginatedResponse[InventoryReportItem]:
    """Return paginated inventory levels across the administrator's owned shops."""
    return reporting_service.get_inventory_report(
        db=db,
        admin_id=current_admin.id,
        shop_id=shop_id,
        low_stock_only=low_stock_only,
        search=search,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/reports/low-stock",
    response_model=PaginatedResponse[InventoryReportItem],
    status_code=status.HTTP_200_OK,
    summary="Get low-stock items across owned shops",
)
def get_low_stock_report_endpoint(
    shop_id: int | None = Query(default=None, gt=0),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> PaginatedResponse[InventoryReportItem]:
    """Return items at or below minimum threshold across the administrator's owned shops."""
    return reporting_service.get_inventory_report(
        db=db,
        admin_id=current_admin.id,
        shop_id=shop_id,
        low_stock_only=True,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/reports/stock-receipts",
    response_model=PaginatedResponse[StockReceiptDetailRead],
    status_code=status.HTTP_200_OK,
    summary="Get stock receipts history across owned shops",
)
def get_stock_receipts_report_endpoint(
    shop_id: int | None = Query(default=None, gt=0),
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> PaginatedResponse[StockReceiptDetailRead]:
    """Return paginated stock receipt history scoped to the administrator's shops."""
    return reporting_service.get_stock_receipts_report(
        db=db,
        admin_id=current_admin.id,
        shop_id=shop_id,
        from_date=from_date,
        to_date=to_date,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/reports/stock-movements",
    response_model=PaginatedResponse[StockMovementDetailRead],
    status_code=status.HTTP_200_OK,
    summary="Get stock movement ledger history across owned shops",
)
def get_stock_movements_report_endpoint(
    shop_id: int | None = Query(default=None, gt=0),
    inventory_item_id: int | None = Query(default=None, gt=0),
    movement_type: StockMovementType | None = Query(default=None),
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> PaginatedResponse[StockMovementDetailRead]:
    """Return paginated inventory movement ledger scoped to the administrator's shops."""
    return reporting_service.get_stock_movements_report(
        db=db,
        admin_id=current_admin.id,
        shop_id=shop_id,
        inventory_item_id=inventory_item_id,
        movement_type=movement_type,
        from_date=from_date,
        to_date=to_date,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/reports/distributions",
    response_model=DistributionReportResponse,
    status_code=status.HTTP_200_OK,
    summary="Get distribution history, shop-wise, and date-wise reports",
)
def get_distributions_report_endpoint(
    shop_id: int | None = Query(default=None, gt=0),
    merchant_id: int | None = Query(default=None, gt=0),
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> DistributionReportResponse:
    """Return paginated distributions plus shop-wise and date-wise aggregates."""
    return reporting_service.get_distributions_report(
        db=db,
        admin_id=current_admin.id,
        shop_id=shop_id,
        merchant_id=merchant_id,
        from_date=from_date,
        to_date=to_date,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/reports/customers",
    response_model=CustomerReportResponse,
    status_code=status.HTTP_200_OK,
    summary="Get aggregated customer statistics across owned shops",
)
def get_customers_report_endpoint(
    shop_id: int | None = Query(default=None, gt=0),
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> CustomerReportResponse:
    """Return shop-wise active and inactive customer counts without personal data."""
    return reporting_service.get_customers_report(
        db=db,
        admin_id=current_admin.id,
        shop_id=shop_id,
    )
