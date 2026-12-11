"""Schema, relationship, constraint, and Pydantic validation tests for Phase 2."""

import pytest
from pydantic import ValidationError

from app.db.base import Base
from app.models import (
    AccountStatus,
    Admin,
    AssignmentStatus,
    Merchant,
    MerchantShopAssignment,
    RationShop,
)
from app.schemas import (
    AdminCreate,
    AdminRead,
    AssignmentCreate,
    MerchantCreate,
    MerchantRead,
    RationShopCreate,
)


def test_all_core_tables_registered_in_metadata() -> None:
    """Ensure all four Phase 2 tables exist in SQLAlchemy Base.metadata."""
    expected_tables = {
        "admins",
        "merchants",
        "ration_shops",
        "merchant_shop_assignments",
    }
    assert expected_tables.issubset(set(Base.metadata.tables.keys()))


def test_primary_keys_and_foreign_keys() -> None:
    """Verify primary key and foreign key relationships across all four tables."""
    admins = Base.metadata.tables["admins"]
    merchants = Base.metadata.tables["merchants"]
    ration_shops = Base.metadata.tables["ration_shops"]
    assignments = Base.metadata.tables["merchant_shop_assignments"]

    assert [col.name for col in admins.primary_key.columns] == ["id"]
    assert [col.name for col in merchants.primary_key.columns] == ["id"]
    assert [col.name for col in ration_shops.primary_key.columns] == ["id"]
    assert [col.name for col in assignments.primary_key.columns] == ["id"]

    merchant_fks = {(fk.parent.name, fk.column.table.name, fk.column.name) for fk in merchants.foreign_keys}
    shop_fks = {(fk.parent.name, fk.column.table.name, fk.column.name) for fk in ration_shops.foreign_keys}
    assignment_fks = {(fk.parent.name, fk.column.table.name, fk.column.name) for fk in assignments.foreign_keys}

    assert ("admin_id", "admins", "id") in merchant_fks
    assert ("admin_id", "admins", "id") in shop_fks
    assert ("merchant_id", "merchants", "id") in assignment_fks
    assert ("shop_id", "ration_shops", "id") in assignment_fks


def test_unique_constraints_defined() -> None:
    """Verify unique constraints for emails, shop_code, and active assignments."""
    admins = Base.metadata.tables["admins"]
    merchants = Base.metadata.tables["merchants"]
    ration_shops = Base.metadata.tables["ration_shops"]
    assignments = Base.metadata.tables["merchant_shop_assignments"]

    assert any(col.unique for col in [admins.c.email])
    assert any(col.unique for col in [merchants.c.email])
    assert any(col.unique for col in [ration_shops.c.shop_code])

    assignment_uniques = {
        tuple(col.name for col in constraint.columns)
        for constraint in assignments.constraints
        if constraint.__class__.__name__ == "UniqueConstraint"
    }
    assert ("merchant_id", "shop_id", "active_guard") in assignment_uniques


def test_orm_relationships_configured() -> None:
    """Verify bidirectional ORM relationships between Admin, Merchant, RationShop, and Assignments."""
    assert Admin.managed_merchants.property.mapper.class_ is Merchant
    assert Admin.managed_shops.property.mapper.class_ is RationShop
    assert Merchant.admin.property.mapper.class_ is Admin
    assert Merchant.shop_assignments.property.mapper.class_ is MerchantShopAssignment
    assert RationShop.admin.property.mapper.class_ is Admin
    assert RationShop.merchant_assignments.property.mapper.class_ is MerchantShopAssignment
    assert MerchantShopAssignment.merchant.property.mapper.class_ is Merchant
    assert MerchantShopAssignment.ration_shop.property.mapper.class_ is RationShop


def test_pydantic_schemas_validate_and_hide_password_hash() -> None:
    """Ensure schemas normalize/validate inputs and exclude password_hash from Read models."""
    admin_in = AdminCreate(
        full_name="System Admin",
        email="  Admin@Example.com ",
        password="StrongPassword123",
    )
    assert admin_in.email == "admin@example.com"
    assert "password_hash" not in AdminRead.model_fields

    merchant_in = MerchantCreate(
        full_name="Ramesh Kumar",
        email="Merchant@Example.com",
        phone_number="+91 9876543210",
        password="MerchantPass123",
        account_status=AccountStatus.ACTIVE,
    )
    assert merchant_in.email == "merchant@example.com"
    assert "admin_id" not in MerchantCreate.model_fields
    assert "password_hash" not in MerchantRead.model_fields

    shop_in = RationShopCreate(
        shop_name="FPS Ward 12",
        shop_code="  fps_012 ",
        address="12 Main Road, Ward 12",
        district="Hyderabad",
        state="Telangana",
        pincode="500001",
        contact_number="9876543210",
    )
    assert shop_in.shop_code == "FPS_012"
    assert "admin_id" not in RationShopCreate.model_fields

    assignment_in = AssignmentCreate(
        merchant_id=1,
        shop_id=1,
    )
    assert assignment_in.merchant_id == 1
    assert assignment_in.shop_id == 1

    with pytest.raises(ValidationError):
        RationShopCreate(
            shop_name="Bad Pincode Shop",
            shop_code="FPS_999",
            address="12 Main Road",
            district="Hyderabad",
            state="Telangana",
            pincode="ABC12",
            contact_number="9876543210",
        )

    with pytest.raises(ValidationError):
        AdminCreate(
            full_name="Weak Pass",
            email="not-an-email",
            password="123",
        )
