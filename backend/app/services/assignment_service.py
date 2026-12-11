"""Business logic service for administrator-managed merchant-shop assignments."""

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.assignment import AssignmentStatus, MerchantShopAssignment
from app.models.merchant import AccountStatus, Merchant
from app.models.ration_shop import RationShop
from app.schemas.assignment import AssignmentCreate, AssignmentDetailRead
from app.services.common import commit_or_handle_db_error
from app.services.merchant_service import get_owned_merchant
from app.services.shop_service import get_owned_shop


def to_assignment_detail(assignment: MerchantShopAssignment) -> AssignmentDetailRead:
    """Serialize an ORM assignment with joined merchant and shop summary fields."""
    return AssignmentDetailRead(
        id=assignment.id,
        merchant_id=assignment.merchant_id,
        shop_id=assignment.shop_id,
        assigned_at=assignment.assigned_at,
        assignment_status=assignment.assignment_status,
        merchant_name=assignment.merchant.full_name,
        merchant_email=assignment.merchant.email,
        merchant_status=assignment.merchant.account_status,
        shop_name=assignment.ration_shop.shop_name,
        shop_code=assignment.ration_shop.shop_code,
    )


def get_owned_assignment(
    db: Session,
    admin_id: int,
    assignment_id: int,
) -> MerchantShopAssignment:
    """Retrieve an assignment whose merchant and shop are owned by the admin, or raise 404."""
    stmt = (
        select(MerchantShopAssignment)
        .join(Merchant, MerchantShopAssignment.merchant_id == Merchant.id)
        .join(RationShop, MerchantShopAssignment.shop_id == RationShop.id)
        .options(
            joinedload(MerchantShopAssignment.merchant),
            joinedload(MerchantShopAssignment.ration_shop),
        )
        .where(
            MerchantShopAssignment.id == assignment_id,
            Merchant.admin_id == admin_id,
            RationShop.admin_id == admin_id,
        )
    )
    assignment = db.scalar(stmt)
    if assignment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assignment not found.",
        )
    return assignment


def create_assignment(
    db: Session,
    admin_id: int,
    payload: AssignmentCreate,
) -> MerchantShopAssignment:
    """Assign an active owned merchant to an owned ration shop."""
    merchant = get_owned_merchant(db, admin_id=admin_id, merchant_id=payload.merchant_id)
    shop = get_owned_shop(db, admin_id=admin_id, shop_id=payload.shop_id)

    if merchant.account_status != AccountStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Cannot assign a {merchant.account_status.value.lower()} merchant "
                "to a ration shop."
            ),
        )

    existing_active = db.scalar(
        select(MerchantShopAssignment.id).where(
            MerchantShopAssignment.merchant_id == merchant.id,
            MerchantShopAssignment.shop_id == shop.id,
            MerchantShopAssignment.assignment_status == AssignmentStatus.ACTIVE,
        )
    )
    if existing_active is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Merchant already has an active assignment to this ration shop.",
        )

    assignment = MerchantShopAssignment(
        merchant_id=merchant.id,
        shop_id=shop.id,
        assignment_status=AssignmentStatus.ACTIVE,
    )
    db.add(assignment)
    commit_or_handle_db_error(
        db,
        conflict_detail="Merchant already has an active assignment to this ration shop.",
    )
    return get_owned_assignment(db, admin_id=admin_id, assignment_id=assignment.id)


def list_assignments(
    db: Session,
    admin_id: int,
    *,
    merchant_id: int | None = None,
    shop_id: int | None = None,
    assignment_status: AssignmentStatus | None = None,
    skip: int = 0,
    limit: int = 20,
) -> tuple[list[MerchantShopAssignment], int]:
    """List assignments scoped strictly to merchants and shops owned by the admin."""
    conditions = [
        Merchant.admin_id == admin_id,
        RationShop.admin_id == admin_id,
    ]
    if merchant_id is not None:
        conditions.append(MerchantShopAssignment.merchant_id == merchant_id)
    if shop_id is not None:
        conditions.append(MerchantShopAssignment.shop_id == shop_id)
    if assignment_status is not None:
        conditions.append(MerchantShopAssignment.assignment_status == assignment_status)

    total = (
        db.scalar(
            select(func.count())
            .select_from(MerchantShopAssignment)
            .join(Merchant, MerchantShopAssignment.merchant_id == Merchant.id)
            .join(RationShop, MerchantShopAssignment.shop_id == RationShop.id)
            .where(*conditions)
        )
        or 0
    )

    items = list(
        db.scalars(
            select(MerchantShopAssignment)
            .join(Merchant, MerchantShopAssignment.merchant_id == Merchant.id)
            .join(RationShop, MerchantShopAssignment.shop_id == RationShop.id)
            .options(
                joinedload(MerchantShopAssignment.merchant),
                joinedload(MerchantShopAssignment.ration_shop),
            )
            .where(*conditions)
            .order_by(MerchantShopAssignment.id.desc())
            .offset(skip)
            .limit(limit)
        ).all()
    )
    return items, total


def deactivate_assignment(
    db: Session,
    admin_id: int,
    assignment_id: int,
) -> MerchantShopAssignment:
    """Deactivate an existing active merchant-shop assignment."""
    assignment = get_owned_assignment(db, admin_id=admin_id, assignment_id=assignment_id)
    if assignment.assignment_status == AssignmentStatus.INACTIVE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Assignment is already inactive.",
        )

    assignment.assignment_status = AssignmentStatus.INACTIVE
    db.add(assignment)
    commit_or_handle_db_error(db)
    return get_owned_assignment(db, admin_id=admin_id, assignment_id=assignment.id)
