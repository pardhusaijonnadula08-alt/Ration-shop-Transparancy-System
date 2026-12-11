"""Business logic service for administrator-managed merchant accounts."""

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.merchant import AccountStatus, Merchant
from app.schemas.merchant import MerchantCreate, MerchantUpdate
from app.services.common import commit_or_handle_db_error, escape_like_pattern


def get_owned_merchant(db: Session, admin_id: int, merchant_id: int) -> Merchant:
    """Retrieve a merchant owned by the specified administrator or raise 404."""
    merchant = db.scalar(
        select(Merchant).where(
            Merchant.id == merchant_id,
            Merchant.admin_id == admin_id,
        )
    )
    if merchant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Merchant not found.",
        )
    return merchant


def create_merchant(db: Session, admin_id: int, payload: MerchantCreate) -> Merchant:
    """Create a new merchant owned by the authenticated administrator."""
    existing = db.scalar(select(Merchant.id).where(Merchant.email == payload.email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A merchant with this email already exists.",
        )

    merchant = Merchant(
        admin_id=admin_id,
        full_name=payload.full_name,
        email=payload.email,
        phone_number=payload.phone_number,
        password_hash=hash_password(payload.password),
        account_status=payload.account_status,
    )
    db.add(merchant)
    commit_or_handle_db_error(
        db,
        conflict_detail="A merchant with this email already exists.",
    )
    db.refresh(merchant)
    return merchant


def list_merchants(
    db: Session,
    admin_id: int,
    *,
    account_status: AccountStatus | None = None,
    search: str | None = None,
    skip: int = 0,
    limit: int = 20,
) -> tuple[list[Merchant], int]:
    """List merchants owned by the authenticated administrator with optional filters."""
    conditions = [Merchant.admin_id == admin_id]

    if account_status is not None:
        conditions.append(Merchant.account_status == account_status)

    if search and search.strip():
        escaped = f"%{escape_like_pattern(search.strip())}%"
        conditions.append(
            or_(
                Merchant.full_name.ilike(escaped, escape="\\"),
                Merchant.email.ilike(escaped, escape="\\"),
                Merchant.phone_number.ilike(escaped, escape="\\"),
            )
        )

    total = db.scalar(select(func.count()).select_from(Merchant).where(*conditions)) or 0
    items = list(
        db.scalars(
            select(Merchant)
            .where(*conditions)
            .order_by(Merchant.id.desc())
            .offset(skip)
            .limit(limit)
        ).all()
    )
    return items, total


def update_merchant(
    db: Session,
    admin_id: int,
    merchant_id: int,
    payload: MerchantUpdate,
) -> Merchant:
    """Update profile fields for a merchant owned by the authenticated administrator."""
    merchant = get_owned_merchant(db, admin_id=admin_id, merchant_id=merchant_id)
    updates = payload.model_dump(exclude_unset=True)

    if "email" in updates and updates["email"] != merchant.email:
        duplicate = db.scalar(
            select(Merchant.id).where(
                Merchant.email == updates["email"],
                Merchant.id != merchant.id,
            )
        )
        if duplicate is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A merchant with this email already exists.",
            )

    if "password" in updates:
        raw_password = updates.pop("password")
        if raw_password is not None:
            merchant.password_hash = hash_password(raw_password)

    for field_name, value in updates.items():
        if value is not None:
            setattr(merchant, field_name, value)

    db.add(merchant)
    commit_or_handle_db_error(
        db,
        conflict_detail="A merchant with this email already exists.",
    )
    db.refresh(merchant)
    return merchant


def update_merchant_status(
    db: Session,
    admin_id: int,
    merchant_id: int,
    target_status: AccountStatus,
) -> Merchant:
    """Transition a merchant's account status while leaving assignments unchanged."""
    merchant = get_owned_merchant(db, admin_id=admin_id, merchant_id=merchant_id)
    if merchant.account_status == target_status:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Merchant account is already {target_status.value.lower()}.",
        )

    merchant.account_status = target_status
    db.add(merchant)
    commit_or_handle_db_error(db)
    db.refresh(merchant)
    return merchant
