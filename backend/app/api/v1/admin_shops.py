"""Administrator endpoints for managing ration shops."""

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_admin
from app.db.session import get_db
from app.models.admin import Admin
from app.schemas.common import PaginatedResponse
from app.schemas.ration_shop import RationShopCreate, RationShopRead, RationShopUpdate
from app.services import shop_service

router = APIRouter(prefix="/admin/shops", tags=["Admin - Ration Shops"])


@router.post(
    "",
    response_model=RationShopRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a ration shop",
    responses={
        status.HTTP_201_CREATED: {"description": "Ration shop registered"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Missing, invalid, or expired Bearer token"},
        status.HTTP_403_FORBIDDEN: {"description": "Caller is not an administrator"},
        status.HTTP_409_CONFLICT: {"description": "Shop code is already registered"},
    },
)
def create_shop_endpoint(
    payload: RationShopCreate,
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> RationShopRead:
    """Register a new ration shop owned by the authenticated administrator."""
    shop = shop_service.create_shop(
        db=db,
        admin_id=current_admin.id,
        payload=payload,
    )
    return RationShopRead.model_validate(shop)


@router.get(
    "",
    response_model=PaginatedResponse[RationShopRead],
    status_code=status.HTTP_200_OK,
    summary="List administrator's ration shops",
    responses={
        status.HTTP_200_OK: {"description": "Paginated list of ration shops owned by the caller"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Missing, invalid, or expired Bearer token"},
        status.HTTP_403_FORBIDDEN: {"description": "Caller is not an administrator"},
    },
)
def list_shops_endpoint(
    district: str | None = Query(default=None, max_length=100, description="Filter by district"),
    state: str | None = Query(default=None, max_length=100, description="Filter by state"),
    pincode: str | None = Query(default=None, max_length=10, description="Filter by PIN code"),
    search: str | None = Query(
        default=None,
        max_length=150,
        description="Search by shop name, code, address, or district",
    ),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> PaginatedResponse[RationShopRead]:
    """List ration shops belonging to the authenticated administrator."""
    items, total = shop_service.list_shops(
        db=db,
        admin_id=current_admin.id,
        district=district,
        state=state,
        pincode=pincode,
        search=search,
        skip=skip,
        limit=limit,
    )
    return PaginatedResponse[RationShopRead](
        items=[RationShopRead.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{shop_id}",
    response_model=RationShopRead,
    status_code=status.HTTP_200_OK,
    summary="Get ration shop details",
    responses={
        status.HTTP_200_OK: {"description": "Ration shop details"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Missing, invalid, or expired Bearer token"},
        status.HTTP_403_FORBIDDEN: {"description": "Caller is not an administrator"},
        status.HTTP_404_NOT_FOUND: {"description": "Ration shop not found"},
    },
)
def get_shop_endpoint(
    shop_id: int = Path(gt=0),
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> RationShopRead:
    """Retrieve a single ration shop owned by the authenticated administrator."""
    shop = shop_service.get_owned_shop(
        db=db,
        admin_id=current_admin.id,
        shop_id=shop_id,
    )
    return RationShopRead.model_validate(shop)


@router.patch(
    "/{shop_id}",
    response_model=RationShopRead,
    status_code=status.HTTP_200_OK,
    summary="Update ration shop details",
    responses={
        status.HTTP_200_OK: {"description": "Ration shop updated"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Missing, invalid, or expired Bearer token"},
        status.HTTP_403_FORBIDDEN: {"description": "Caller is not an administrator"},
        status.HTTP_404_NOT_FOUND: {"description": "Ration shop not found"},
        status.HTTP_409_CONFLICT: {"description": "Shop code is already registered"},
    },
)
def update_shop_endpoint(
    payload: RationShopUpdate,
    shop_id: int = Path(gt=0),
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> RationShopRead:
    """Update details for a ration shop owned by the authenticated administrator."""
    shop = shop_service.update_shop(
        db=db,
        admin_id=current_admin.id,
        shop_id=shop_id,
        payload=payload,
    )
    return RationShopRead.model_validate(shop)
