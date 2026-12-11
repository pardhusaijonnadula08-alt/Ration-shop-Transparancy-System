"""Merchant customer-management endpoints scoped to an actively assigned ration shop."""

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_merchant_assigned_shop
from app.db.session import get_db
from app.models.customer import RationCardType
from app.models.ration_shop import RationShop
from app.schemas.common import PaginatedResponse
from app.schemas.customer import CustomerCreate, CustomerRead, CustomerUpdate
from app.services import customer_service

router = APIRouter(
    prefix="/merchant/shops/{shop_id}/customers",
    tags=["Merchant - Customers"],
)


@router.post(
    "",
    response_model=CustomerRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register a customer under an assigned shop",
)
def create_customer_endpoint(
    payload: CustomerCreate,
    assigned_shop: RationShop = Depends(get_merchant_assigned_shop),
    db: Session = Depends(get_db),
) -> CustomerRead:
    """Register a ration card holder under the actively assigned shop."""
    customer = customer_service.create_customer(
        db=db,
        shop_id=assigned_shop.id,
        payload=payload,
    )
    return CustomerRead.model_validate(customer)


@router.get(
    "",
    response_model=PaginatedResponse[CustomerRead],
    status_code=status.HTTP_200_OK,
    summary="List customers for an assigned shop",
)
def list_customers_endpoint(
    is_active: bool | None = Query(default=None, description="Filter by active status"),
    card_type: RationCardType | None = Query(default=None, description="Filter by card type"),
    search: str | None = Query(
        default=None,
        max_length=120,
        description="Search by ration card number or head of family",
    ),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    assigned_shop: RationShop = Depends(get_merchant_assigned_shop),
    db: Session = Depends(get_db),
) -> PaginatedResponse[CustomerRead]:
    """List and filter customers belonging to the assigned ration shop."""
    items, total = customer_service.list_shop_customers(
        db=db,
        shop_id=assigned_shop.id,
        is_active=is_active,
        card_type=card_type,
        search=search,
        skip=skip,
        limit=limit,
    )
    return PaginatedResponse[CustomerRead](
        items=[CustomerRead.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{customer_id}",
    response_model=CustomerRead,
    status_code=status.HTTP_200_OK,
    summary="Get customer details",
)
def get_customer_endpoint(
    customer_id: int = Path(gt=0),
    assigned_shop: RationShop = Depends(get_merchant_assigned_shop),
    db: Session = Depends(get_db),
) -> CustomerRead:
    """Retrieve a customer record belonging to the assigned shop."""
    customer = customer_service.get_shop_customer(
        db=db,
        shop_id=assigned_shop.id,
        customer_id=customer_id,
    )
    return CustomerRead.model_validate(customer)


@router.patch(
    "/{customer_id}",
    response_model=CustomerRead,
    status_code=status.HTTP_200_OK,
    summary="Update customer details or active status",
)
def update_customer_endpoint(
    payload: CustomerUpdate,
    customer_id: int = Path(gt=0),
    assigned_shop: RationShop = Depends(get_merchant_assigned_shop),
    db: Session = Depends(get_db),
) -> CustomerRead:
    """Update a customer record belonging to the assigned ration shop."""
    customer = customer_service.update_customer(
        db=db,
        shop_id=assigned_shop.id,
        customer_id=customer_id,
        payload=payload,
    )
    return CustomerRead.model_validate(customer)
