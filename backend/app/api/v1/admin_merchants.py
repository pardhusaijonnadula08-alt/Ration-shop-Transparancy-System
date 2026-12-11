"""Administrator endpoints for managing merchant accounts."""

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_admin
from app.db.session import get_db
from app.models.admin import Admin
from app.models.merchant import AccountStatus
from app.schemas.common import PaginatedResponse
from app.schemas.merchant import MerchantCreate, MerchantRead, MerchantUpdate
from app.services import merchant_service

router = APIRouter(prefix="/admin/merchants", tags=["Admin - Merchants"])


@router.post(
    "",
    response_model=MerchantRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a merchant account",
    responses={
        status.HTTP_201_CREATED: {"description": "Merchant account created"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Missing, invalid, or expired Bearer token"},
        status.HTTP_403_FORBIDDEN: {"description": "Caller is not an administrator"},
        status.HTTP_409_CONFLICT: {"description": "Email is already registered to another merchant"},
    },
)
def create_merchant_endpoint(
    payload: MerchantCreate,
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> MerchantRead:
    """Create a new merchant owned by the authenticated administrator."""
    merchant = merchant_service.create_merchant(
        db=db,
        admin_id=current_admin.id,
        payload=payload,
    )
    return MerchantRead.model_validate(merchant)


@router.get(
    "",
    response_model=PaginatedResponse[MerchantRead],
    status_code=status.HTTP_200_OK,
    summary="List administrator's merchants",
    responses={
        status.HTTP_200_OK: {"description": "Paginated list of merchants owned by the caller"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Missing, invalid, or expired Bearer token"},
        status.HTTP_403_FORBIDDEN: {"description": "Caller is not an administrator"},
    },
)
def list_merchants_endpoint(
    account_status: AccountStatus | None = Query(default=None, description="Filter by account status"),
    search: str | None = Query(default=None, max_length=120, description="Search by name, email, or phone"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> PaginatedResponse[MerchantRead]:
    """List merchants belonging to the authenticated administrator."""
    items, total = merchant_service.list_merchants(
        db=db,
        admin_id=current_admin.id,
        account_status=account_status,
        search=search,
        skip=skip,
        limit=limit,
    )
    return PaginatedResponse[MerchantRead](
        items=[MerchantRead.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{merchant_id}",
    response_model=MerchantRead,
    status_code=status.HTTP_200_OK,
    summary="Get merchant details",
    responses={
        status.HTTP_200_OK: {"description": "Merchant details"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Missing, invalid, or expired Bearer token"},
        status.HTTP_403_FORBIDDEN: {"description": "Caller is not an administrator"},
        status.HTTP_404_NOT_FOUND: {"description": "Merchant not found"},
    },
)
def get_merchant_endpoint(
    merchant_id: int = Path(gt=0),
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> MerchantRead:
    """Retrieve a single merchant owned by the authenticated administrator."""
    merchant = merchant_service.get_owned_merchant(
        db=db,
        admin_id=current_admin.id,
        merchant_id=merchant_id,
    )
    return MerchantRead.model_validate(merchant)


@router.patch(
    "/{merchant_id}",
    response_model=MerchantRead,
    status_code=status.HTTP_200_OK,
    summary="Update merchant details",
    responses={
        status.HTTP_200_OK: {"description": "Merchant updated"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Missing, invalid, or expired Bearer token"},
        status.HTTP_403_FORBIDDEN: {"description": "Caller is not an administrator"},
        status.HTTP_404_NOT_FOUND: {"description": "Merchant not found"},
        status.HTTP_409_CONFLICT: {"description": "Email is already registered to another merchant"},
    },
)
def update_merchant_endpoint(
    payload: MerchantUpdate,
    merchant_id: int = Path(gt=0),
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> MerchantRead:
    """Update profile fields for a merchant owned by the authenticated administrator."""
    merchant = merchant_service.update_merchant(
        db=db,
        admin_id=current_admin.id,
        merchant_id=merchant_id,
        payload=payload,
    )
    return MerchantRead.model_validate(merchant)


@router.patch(
    "/{merchant_id}/activate",
    response_model=MerchantRead,
    status_code=status.HTTP_200_OK,
    summary="Activate merchant account",
    responses={
        status.HTTP_200_OK: {"description": "Merchant account activated"},
        status.HTTP_400_BAD_REQUEST: {"description": "Merchant account is already active"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Missing, invalid, or expired Bearer token"},
        status.HTTP_403_FORBIDDEN: {"description": "Caller is not an administrator"},
        status.HTTP_404_NOT_FOUND: {"description": "Merchant not found"},
    },
)
def activate_merchant_endpoint(
    merchant_id: int = Path(gt=0),
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> MerchantRead:
    """Activate an existing merchant owned by the authenticated administrator."""
    merchant = merchant_service.update_merchant_status(
        db=db,
        admin_id=current_admin.id,
        merchant_id=merchant_id,
        target_status=AccountStatus.ACTIVE,
    )
    return MerchantRead.model_validate(merchant)


@router.patch(
    "/{merchant_id}/deactivate",
    response_model=MerchantRead,
    status_code=status.HTTP_200_OK,
    summary="Deactivate merchant account",
    responses={
        status.HTTP_200_OK: {"description": "Merchant account deactivated"},
        status.HTTP_400_BAD_REQUEST: {"description": "Merchant account is already inactive"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Missing, invalid, or expired Bearer token"},
        status.HTTP_403_FORBIDDEN: {"description": "Caller is not an administrator"},
        status.HTTP_404_NOT_FOUND: {"description": "Merchant not found"},
    },
)
def deactivate_merchant_endpoint(
    merchant_id: int = Path(gt=0),
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> MerchantRead:
    """Deactivate an existing merchant without altering shop assignments."""
    merchant = merchant_service.update_merchant_status(
        db=db,
        admin_id=current_admin.id,
        merchant_id=merchant_id,
        target_status=AccountStatus.INACTIVE,
    )
    return MerchantRead.model_validate(merchant)


@router.patch(
    "/{merchant_id}/suspend",
    response_model=MerchantRead,
    status_code=status.HTTP_200_OK,
    summary="Suspend merchant account",
    responses={
        status.HTTP_200_OK: {"description": "Merchant account suspended"},
        status.HTTP_400_BAD_REQUEST: {"description": "Merchant account is already suspended"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Missing, invalid, or expired Bearer token"},
        status.HTTP_403_FORBIDDEN: {"description": "Caller is not an administrator"},
        status.HTTP_404_NOT_FOUND: {"description": "Merchant not found"},
    },
)
def suspend_merchant_endpoint(
    merchant_id: int = Path(gt=0),
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> MerchantRead:
    """Suspend an existing merchant without altering shop assignments."""
    merchant = merchant_service.update_merchant_status(
        db=db,
        admin_id=current_admin.id,
        merchant_id=merchant_id,
        target_status=AccountStatus.SUSPENDED,
    )
    return MerchantRead.model_validate(merchant)
