"""Business logic service for shop-scoped ration shop customer records."""

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.customer import Customer, RationCardType
from app.schemas.customer import CustomerCreate, CustomerUpdate
from app.services.common import commit_or_handle_db_error, escape_like_pattern


def get_shop_customer(db: Session, shop_id: int, customer_id: int) -> Customer:
    """Retrieve a customer belonging to `shop_id` or raise 404."""
    customer = db.scalar(
        select(Customer).where(
            Customer.id == customer_id,
            Customer.shop_id == shop_id,
        )
    )
    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found.",
        )
    return customer


def create_customer(db: Session, shop_id: int, payload: CustomerCreate) -> Customer:
    """Register a beneficiary customer under `shop_id` with unique ration card validation."""
    duplicate = db.scalar(
        select(Customer.id).where(
            Customer.ration_card_number == payload.ration_card_number
        )
    )
    if duplicate is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A customer with this ration card number already exists.",
        )

    customer = Customer(
        shop_id=shop_id,
        ration_card_number=payload.ration_card_number,
        card_type=payload.card_type,
        head_of_family=payload.head_of_family,
        phone_number=payload.phone_number,
        address=payload.address,
        family_members_count=payload.family_members_count,
        is_active=True,
    )
    db.add(customer)
    commit_or_handle_db_error(
        db,
        conflict_detail="A customer with this ration card number already exists.",
    )
    db.refresh(customer)
    return customer


def list_shop_customers(
    db: Session,
    shop_id: int,
    *,
    is_active: bool | None = None,
    card_type: RationCardType | None = None,
    search: str | None = None,
    skip: int = 0,
    limit: int = 20,
) -> tuple[list[Customer], int]:
    """List customers for `shop_id` with status, card type, and search filters."""
    conditions = [Customer.shop_id == shop_id]

    if is_active is not None:
        conditions.append(Customer.is_active == is_active)

    if card_type is not None:
        conditions.append(Customer.card_type == card_type)

    if search and search.strip():
        escaped = f"%{escape_like_pattern(search.strip())}%"
        conditions.append(
            or_(
                Customer.ration_card_number.ilike(escaped, escape="\\"),
                Customer.head_of_family.ilike(escaped, escape="\\"),
            )
        )

    total = db.scalar(select(func.count()).select_from(Customer).where(*conditions)) or 0
    items = list(
        db.scalars(
            select(Customer)
            .where(*conditions)
            .order_by(Customer.id.desc())
            .offset(skip)
            .limit(limit)
        ).all()
    )
    return items, total


def update_customer(
    db: Session,
    *,
    shop_id: int,
    customer_id: int,
    payload: CustomerUpdate,
) -> Customer:
    """Update a customer record belonging to `shop_id`."""
    customer = get_shop_customer(db, shop_id=shop_id, customer_id=customer_id)
    updates = payload.model_dump(exclude_unset=True)

    if (
        "ration_card_number" in updates
        and updates["ration_card_number"] != customer.ration_card_number
    ):
        duplicate = db.scalar(
            select(Customer.id).where(
                Customer.ration_card_number == updates["ration_card_number"],
                Customer.id != customer.id,
            )
        )
        if duplicate is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A customer with this ration card number already exists.",
            )

    for field_name, value in updates.items():
        if value is not None:
            setattr(customer, field_name, value)

    db.add(customer)
    commit_or_handle_db_error(
        db,
        conflict_detail="A customer with this ration card number already exists.",
    )
    db.refresh(customer)
    return customer
