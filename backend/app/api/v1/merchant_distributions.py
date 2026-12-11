"""Merchant ration-distribution endpoints scoped to an actively assigned ration shop."""

from datetime import date

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_merchant, get_merchant_assigned_shop
from app.db.session import get_db
from app.models.merchant import Merchant
from app.models.ration_shop import RationShop
from app.schemas.common import PaginatedResponse
from app.schemas.distribution import DistributionCreate, DistributionDetailRead
from app.services import distribution_service

router = APIRouter(
    prefix="/merchant/shops/{shop_id}/distributions",
    tags=["Merchant - Distributions"],
)


@router.post(
    "",
    response_model=DistributionDetailRead,
    status_code=status.HTTP_201_CREATED,
    summary="Record a ration distribution and deduct stock atomically",
)
def create_distribution_endpoint(
    payload: DistributionCreate,
    assigned_shop: RationShop = Depends(get_merchant_assigned_shop),
    current_merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
) -> DistributionDetailRead:
    """Validate stock and customer ownership, compute totals server-side, and deduct stock."""
    tx = distribution_service.record_distribution(
        db=db,
        shop_id=assigned_shop.id,
        merchant_id=current_merchant.id,
        payload=payload,
    )
    return distribution_service.to_distribution_detail(tx)


@router.get(
    "",
    response_model=PaginatedResponse[DistributionDetailRead],
    status_code=status.HTTP_200_OK,
    summary="List shop distribution history",
)
def list_distributions_endpoint(
    customer_id: int | None = Query(default=None, gt=0),
    inventory_item_id: int | None = Query(default=None, gt=0),
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    assigned_shop: RationShop = Depends(get_merchant_assigned_shop),
    db: Session = Depends(get_db),
) -> PaginatedResponse[DistributionDetailRead]:
    """List ration distribution transactions for the assigned shop."""
    items, total = distribution_service.list_shop_distributions(
        db=db,
        shop_id=assigned_shop.id,
        customer_id=customer_id,
        inventory_item_id=inventory_item_id,
        from_date=from_date,
        to_date=to_date,
        skip=skip,
        limit=limit,
    )
    return PaginatedResponse[DistributionDetailRead](
        items=[distribution_service.to_distribution_detail(tx) for tx in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{transaction_id}",
    response_model=DistributionDetailRead,
    status_code=status.HTTP_200_OK,
    summary="Get distribution transaction details",
)
def get_distribution_endpoint(
    transaction_id: int = Path(gt=0),
    assigned_shop: RationShop = Depends(get_merchant_assigned_shop),
    db: Session = Depends(get_db),
) -> DistributionDetailRead:
    """Retrieve a single distribution transaction belonging to the assigned shop."""
    tx = distribution_service.get_shop_distribution(
        db=db,
        shop_id=assigned_shop.id,
        transaction_id=transaction_id,
    )
    return distribution_service.to_distribution_detail(tx)
