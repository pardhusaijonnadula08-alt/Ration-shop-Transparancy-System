"""USER-role endpoints for profile, password change, and read-only shop/commodity views."""

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_portal_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import (
    ChangePasswordResponse,
    UserChangePasswordRequest,
    UserRead,
)
from app.schemas.common import PaginatedResponse
from app.schemas.user_portal import (
    PublicInventoryItemRead,
    PublicRationShopRead,
    PublicShopDetailResponse,
    UserDashboardResponse,
)
from app.services import auth_service, user_portal_service

router = APIRouter(prefix="/user", tags=["User - Citizen Portal"])


@router.get(
    "/profile",
    response_model=UserRead,
    status_code=status.HTTP_200_OK,
    summary="Get authenticated user profile",
)
def get_user_profile(
    current_user: User = Depends(get_current_portal_user),
) -> UserRead:
    """Return the authenticated USER account profile without password hash."""
    return UserRead.model_validate(current_user)


@router.post(
    "/change-password",
    response_model=ChangePasswordResponse,
    status_code=status.HTTP_200_OK,
    summary="Change authenticated user password",
)
def user_change_password(
    payload: UserChangePasswordRequest,
    current_user: User = Depends(get_current_portal_user),
    db: Session = Depends(get_db),
) -> ChangePasswordResponse:
    """Verify current password and update the authenticated USER account's password."""
    return auth_service.change_user_password(
        db=db,
        user=current_user,
        current_password=payload.current_password,
        new_password=payload.new_password,
    )


@router.get(
    "/dashboard",
    response_model=UserDashboardResponse,
    status_code=status.HTTP_200_OK,
    summary="Get simplified citizen user dashboard",
)
def get_user_dashboard_endpoint(
    _current_user: User = Depends(get_current_portal_user),
    db: Session = Depends(get_db),
) -> UserDashboardResponse:
    """Return registered shop counts and ledger-calculated commodity availability."""
    return user_portal_service.get_user_dashboard(db=db)


@router.get(
    "/shops",
    response_model=PaginatedResponse[PublicRationShopRead],
    status_code=status.HTTP_200_OK,
    summary="List registered ration shops",
)
def list_public_shops_endpoint(
    search: str | None = Query(default=None, max_length=150),
    district: str | None = Query(default=None, max_length=100),
    state: str | None = Query(default=None, max_length=100),
    pincode: str | None = Query(default=None, max_length=10),
    active_only: bool = Query(
        default=False,
        description="Only show shops with active merchant assignments",
    ),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    _current_user: User = Depends(get_current_portal_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[PublicRationShopRead]:
    """List ration shops visible to authenticated USER accounts without internal PII."""
    return user_portal_service.list_public_shops(
        db=db,
        search=search,
        district=district,
        state=state,
        pincode=pincode,
        active_only=active_only,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/shops/{shop_id}",
    response_model=PublicShopDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Get ration shop details with commodity availability and prices",
)
def get_public_shop_detail_endpoint(
    shop_id: int = Path(gt=0),
    _current_user: User = Depends(get_current_portal_user),
    db: Session = Depends(get_db),
) -> PublicShopDetailResponse:
    """Return public shop details and ledger-computed commodity availability and prices."""
    return user_portal_service.get_public_shop_detail(db=db, shop_id=shop_id)


@router.get(
    "/shops/{shop_id}/inventory",
    response_model=PaginatedResponse[PublicInventoryItemRead],
    status_code=status.HTTP_200_OK,
    summary="List commodities, available quantity, and prices at a selected shop",
)
def list_public_shop_inventory_endpoint(
    shop_id: int = Path(gt=0),
    search: str | None = Query(default=None, max_length=100),
    in_stock_only: bool = Query(default=False),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    _current_user: User = Depends(get_current_portal_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[PublicInventoryItemRead]:
    """Return read-only ledger-computed commodity availability and prices for a shop."""
    return user_portal_service.list_public_commodities(
        db=db,
        shop_id=shop_id,
        search=search,
        in_stock_only=in_stock_only,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/commodities",
    response_model=PaginatedResponse[PublicInventoryItemRead],
    status_code=status.HTTP_200_OK,
    summary="List commodities, available quantity, and prices across shops",
)
def list_public_commodities_endpoint(
    shop_id: int | None = Query(default=None, gt=0),
    search: str | None = Query(default=None, max_length=100),
    in_stock_only: bool = Query(default=False),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    _current_user: User = Depends(get_current_portal_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[PublicInventoryItemRead]:
    """Return read-only ledger-computed commodity availability and prices across shops."""
    return user_portal_service.list_public_commodities(
        db=db,
        shop_id=shop_id,
        search=search,
        in_stock_only=in_stock_only,
        skip=skip,
        limit=limit,
    )
