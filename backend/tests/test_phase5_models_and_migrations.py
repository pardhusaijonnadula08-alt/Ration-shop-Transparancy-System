"""Tests for Phase 5 ORM models, schemas, and Alembic 0002 upgrade/downgrade behavior."""

from decimal import Decimal
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from pydantic import ValidationError
from sqlalchemy import create_engine, inspect

from app.core import config as app_config
from app.db.base import Base
from app.models import (
    Customer,
    DistributionTransaction,
    InventoryItem,
    Merchant,
    RationCardType,
    RationShop,
    StockUnit,
)
from app.schemas import (
    CustomerCreate,
    DistributionCreate,
    InventoryItemCreate,
    InventoryItemRead,
    MerchantChangePasswordRequest,
)


def test_phase5_tables_constraints_and_relationships() -> None:
    """Verify Phase 5 tables, PKs, FKs, unique/check constraints, and relationships."""
    expected_tables = {
        "admins",
        "merchants",
        "ration_shops",
        "merchant_shop_assignments",
        "inventory_items",
        "customers",
        "distribution_transactions",
    }
    assert expected_tables.issubset(set(Base.metadata.tables.keys()))

    inventory = Base.metadata.tables["inventory_items"]
    customers = Base.metadata.tables["customers"]
    distributions = Base.metadata.tables["distribution_transactions"]

    # Foreign keys
    assert {
        (fk.parent.name, fk.column.table.name, fk.column.name)
        for fk in inventory.foreign_keys
    } == {("shop_id", "ration_shops", "id")}
    assert {
        (fk.parent.name, fk.column.table.name, fk.column.name)
        for fk in customers.foreign_keys
    } == {("shop_id", "ration_shops", "id")}
    assert {
        (fk.parent.name, fk.column.table.name, fk.column.name)
        for fk in distributions.foreign_keys
    } == {
        ("shop_id", "ration_shops", "id"),
        ("merchant_id", "merchants", "id"),
        ("customer_id", "customers", "id"),
        ("inventory_item_id", "inventory_items", "id"),
    }

    # Unique constraints
    inv_uniques = {
        tuple(col.name for col in c.columns)
        for c in inventory.constraints
        if c.__class__.__name__ == "UniqueConstraint"
    }
    assert ("shop_id", "item_name") in inv_uniques
    assert any(col.unique for col in [customers.c.ration_card_number])

    # ORM relationships
    assert RationShop.inventory_items.property.mapper.class_ is InventoryItem
    assert RationShop.customers.property.mapper.class_ is Customer
    assert RationShop.distribution_transactions.property.mapper.class_ is DistributionTransaction
    assert Merchant.distribution_transactions.property.mapper.class_ is DistributionTransaction
    assert InventoryItem.ration_shop.property.mapper.class_ is RationShop
    assert Customer.ration_shop.property.mapper.class_ is RationShop
    assert DistributionTransaction.inventory_item.property.mapper.class_ is InventoryItem


def test_phase5_schemas_reject_untrusted_fields_and_invalid_values() -> None:
    """Ensure strict Decimal validation, low-stock calculation, and extra='forbid' protections."""
    inv_in = InventoryItemCreate(
        item_name="  Parboiled   Rice ",
        unit=StockUnit.KG,
        quantity_available=Decimal("10.00"),
        price_per_unit=Decimal("3.00"),
        minimum_threshold=Decimal("15.00"),
    )
    assert inv_in.item_name == "Parboiled Rice"

    inv_read = InventoryItemRead(
        id=1,
        shop_id=2,
        item_name="Parboiled Rice",
        unit=StockUnit.KG,
        quantity_available=Decimal("10.00"),
        price_per_unit=Decimal("3.00"),
        minimum_threshold=Decimal("15.00"),
        created_at="2026-12-11T12:00:00",  # type: ignore[arg-type]
        updated_at="2026-12-11T12:00:00",  # type: ignore[arg-type]
    )
    assert inv_read.is_low_stock is True

    # Client cannot inject shop_id or negative stock
    with pytest.raises(ValidationError):
        InventoryItemCreate(
            item_name="Rice",
            unit=StockUnit.KG,
            quantity_available=Decimal("5.00"),
            price_per_unit=Decimal("2.00"),
            shop_id=99,  # type: ignore[call-arg]
        )
    with pytest.raises(ValidationError):
        InventoryItemCreate(
            item_name="Rice",
            unit=StockUnit.KG,
            quantity_available=Decimal("-1.00"),
            price_per_unit=Decimal("2.00"),
        )

    cust_in = CustomerCreate(
        ration_card_number="  rc_2026_001 ",
        card_type=RationCardType.AAY,
        head_of_family="  Sita   Devi ",
        phone_number="9876543210",
        address="12 Main Street, Ward 5",
        family_members_count=4,
    )
    assert cust_in.ration_card_number == "RC_2026_001"
    assert cust_in.head_of_family == "Sita Devi"

    with pytest.raises(ValidationError):
        CustomerCreate(
            ration_card_number="RC_2026_002",
            head_of_family="Sita Devi",
            phone_number="9876543210",
            address="12 Main Street",
            family_members_count=0,
        )

    dist_in = DistributionCreate(
        customer_id=1,
        inventory_item_id=1,
        quantity_distributed=Decimal("5.00"),
        remarks="  Monthly quota  ",
    )
    assert dist_in.remarks == "Monthly quota"

    # Client cannot inject unit_price, total_amount, merchant_id, or shop_id, nor <= 0 qty
    for bad_kwargs in (
        {"customer_id": 1, "inventory_item_id": 1, "quantity_distributed": Decimal("0.00")},
        {"customer_id": 1, "inventory_item_id": 1, "quantity_distributed": Decimal("1.00"), "unit_price": "0.01"},
        {"customer_id": 1, "inventory_item_id": 1, "quantity_distributed": Decimal("1.00"), "total_amount": "1.00"},
        {"customer_id": 1, "inventory_item_id": 1, "quantity_distributed": Decimal("1.00"), "merchant_id": 9},
        {"customer_id": 1, "inventory_item_id": 1, "quantity_distributed": Decimal("1.00"), "shop_id": 9},
    ):
        with pytest.raises(ValidationError):
            DistributionCreate(**bad_kwargs)  # type: ignore[arg-type]

    pw_change = MerchantChangePasswordRequest(
        current_password="OldPassword1",
        new_password="NewPassword#2",
        confirm_password="NewPassword#2",
    )
    assert pw_change.new_password == "NewPassword#2"


def test_alembic_0002_mysql_upgrade_and_downgrade_sql(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify Alembic 0002 emits valid additive MySQL upgrade and clean downgrade DDL."""
    backend_dir = Path(__file__).resolve().parents[1]
    cfg = Config(str(backend_dir / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "alembic"))

    monkeypatch.setattr(
        app_config.Settings,
        "sqlalchemy_database_uri",
        property(lambda _self: "mysql+pymysql://user:pass@localhost:3306/ration_shop_db?charset=utf8mb4"),
    )

    command.upgrade(cfg, "0001_create_core_tables:0002_merchant_ops_tables", sql=True)
    upgrade_sql = capsys.readouterr().out
    assert "CREATE TABLE inventory_items" in upgrade_sql
    assert "CREATE TABLE customers" in upgrade_sql
    assert "CREATE TABLE distribution_transactions" in upgrade_sql
    assert "ck_inventory_items_quantity_non_negative" in upgrade_sql
    assert "ck_customers_family_members_positive" in upgrade_sql
    assert "ck_distribution_transactions_quantity_positive" in upgrade_sql
    assert "uq_inventory_items_shop_id_item_name" in upgrade_sql
    assert "uq_customers_ration_card_number" in upgrade_sql
    assert "UPDATE alembic_version SET version_num='0002_merchant_ops_tables'" in upgrade_sql

    command.downgrade(cfg, "0002_merchant_ops_tables:0001_create_core_tables", sql=True)
    downgrade_sql = capsys.readouterr().out
    assert "DROP TABLE distribution_transactions" in downgrade_sql
    assert "DROP TABLE customers" in downgrade_sql
    assert "DROP TABLE inventory_items" in downgrade_sql
    assert "DROP TABLE admins" not in downgrade_sql
    assert "DROP TABLE merchants" not in downgrade_sql
    assert "DROP TABLE ration_shops" not in downgrade_sql
    assert "DROP TABLE merchant_shop_assignments" not in downgrade_sql
    assert "UPDATE alembic_version SET version_num='0001_create_core_tables'" in downgrade_sql


def test_phase5_tables_create_cleanly_in_metadata() -> None:
    """Verify all 7 tables (Phases 2 and 5) initialize cleanly via SQLAlchemy metadata."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    table_names = set(inspect(engine).get_table_names())
    assert {
        "admins",
        "merchants",
        "ration_shops",
        "merchant_shop_assignments",
        "inventory_items",
        "customers",
        "distribution_transactions",
    }.issubset(table_names)
    engine.dispose()
