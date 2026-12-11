"""Merchant profile, password change, and assigned ration shop endpoints."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_merchant, get_merchant_assigned_shop
from app.db.session import get_db
from app.models.merchant import Merchant
from app.models.ration_shop import RationShop
from app.schemas.auth import ChangePasswordResponse, MerchantChangePasswordRequest
from app.schemas.merchant import MerchantRead
from app.schemas.ration_shop import RationShopRead
from app.services import auth_service, inventory_service

router = APIRouter(prefix="/merchant", tags=["Merchant - Profile & Shops"])


@router.get(
    "/profile",
    response_model=MerchantRead,
    status_code=status.HTTP_200_OK,
    summary="Get authenticated merchant profile",
)
def get_merchant_profile(
    current_merchant: Merchant = Depends(get_current_merchant),
) -> MerchantRead:
    """Return the authenticated active merchant's profile (excludes password hash)."""
    return MerchantRead.model_validate(current_merchant)


@router.post(
    "/change-password",
    response_model=ChangePasswordResponse,
    status_code=status.HTTP_200_OK,
    summary="Change authenticated merchant password",
)
def merchant_change_password(
    payload: MerchantChangePasswordRequest,
    current_merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
) -> ChangePasswordResponse:
    """Verify the current password and update the authenticated merchant's password."""
    return auth_service.change_merchant_password(
        db=db,
        merchant=current_merchant,
        current_password=payload.current_password,
        new_password=payload.new_password,
    )


@router.get(
    "/shops",
    response_model=list[RationShopRead],
    status_code=status.HTTP_200_OK,
    summary="List ration shops actively assigned to the merchant",
)
def list_my_assigned_shops(
    current_merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
) -> list[RationShopRead]:
    """Return only ration shops where the caller holds an ACTIVE assignment."""
    shops = inventory_service.list_assigned_shops(db=db, merchant_id=current_merchant.id)
    return [RationShopRead.model_validate(shop) for shop in shops]


@router.get(
    "/shops/{shop_id}",
    response_model=RationShopRead,
    status_code=status.HTTP_200_OK,
    summary="Get assigned ration shop details",
)
def get_my_assigned_shop(
    assigned_shop: RationShop = Depends(get_merchant_assigned_shop),
) -> RationShopRead:
    """Return details for a ration shop actively assigned to the authenticated merchant."""
    return RationShopRead.model_validate(assigned_shop)
