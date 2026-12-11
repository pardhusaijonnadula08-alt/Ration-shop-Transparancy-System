"""Live MySQL 8.0 integration tests for transactions, row-level locking, and concurrency.

These tests verify real MySQL InnoDB behavior (`SELECT ... FOR UPDATE` and atomic
rollbacks) using uniquely named temporary records that are cleaned up in `finally`
so existing project data is never modified or deleted.
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal
import uuid

import pytest
from fastapi import HTTPException
from sqlalchemy import delete, inspect

from app.core.security import hash_password
from app.db.session import SessionLocal, check_database_connection, engine
from app.models.admin import Admin
from app.models.assignment import AssignmentStatus, MerchantShopAssignment
from app.models.customer import Customer, RationCardType
from app.models.distribution import DistributionTransaction
from app.models.inventory import InventoryItem, StockUnit
from app.models.merchant import AccountStatus, Merchant
from app.models.ration_shop import RationShop
from app.models.stock_ledger import InventoryStockMovement, StockReceipt
from app.models.user import User
from app.schemas.auth import UserRegisterRequest
from app.schemas.distribution import DistributionCreate
from app.schemas.inventory import InventoryItemCreate, InventoryItemUpdate
from app.schemas.stock_ledger import StockReceiptCreate
from app.services.auth_service import register_user
from app.services.distribution_service import record_distribution
from app.services.inventory_service import create_inventory_item, update_inventory_item
from app.services.reporting_service import get_admin_dashboard
from app.services.stock_ledger_service import compute_ledger_summary, record_stock_receipt


def _require_live_mysql() -> None:
    connected, reason = check_database_connection()
    if not connected:
        pytest.skip(f"Live MySQL not reachable in this environment: {reason}")


def test_mysql_live_schema_constraints_and_concurrent_distribution_locking() -> None:
    """Verify MySQL 8.0 schema, stock receipts, and row-locked concurrent stock deduction."""
    _require_live_mysql()

    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    assert {
        "admins",
        "merchants",
        "ration_shops",
        "merchant_shop_assignments",
        "inventory_items",
        "customers",
        "distribution_transactions",
        "stock_receipts",
        "inventory_stock_movements",
        "users",
    }.issubset(tables)

    tag = uuid.uuid4().hex[:10]
    created_ids: dict[str, int] = {}

    setup_db = SessionLocal()
    try:
        admin = Admin(
            full_name=f"MySQL Test Admin {tag}",
            email=f"mysql.admin.{tag}@ration.local",
            password_hash=hash_password("MysqlTest#2026"),
        )
        setup_db.add(admin)
        setup_db.flush()
        created_ids["admin_id"] = admin.id

        merchant = Merchant(
            admin_id=admin.id,
            full_name=f"MySQL Merchant {tag}",
            email=f"mysql.merch.{tag}@ration.local",
            phone_number="9999900001",
            password_hash=hash_password("MysqlMerch#2026"),
            account_status=AccountStatus.ACTIVE,
        )
        shop = RationShop(
            admin_id=admin.id,
            shop_name=f"MySQL Shop {tag}",
            shop_code=f"MYS_{tag.upper()}",
            address="100 InnoDB Lane",
            district="Hyderabad",
            state="Telangana",
            pincode="500001",
            contact_number="9999900001",
        )
        setup_db.add_all([merchant, shop])
        setup_db.flush()
        created_ids["merchant_id"] = merchant.id
        created_ids["shop_id"] = shop.id

        assignment = MerchantShopAssignment(
            merchant_id=merchant.id,
            shop_id=shop.id,
            assignment_status=AssignmentStatus.ACTIVE,
        )
        customer = Customer(
            shop_id=shop.id,
            ration_card_number=f"RC_MYS_{tag.upper()}",
            card_type=RationCardType.AAY,
            head_of_family="Concurrent Test Customer",
            phone_number="9999900002",
            address="200 Lock Street",
            family_members_count=4,
            is_active=True,
        )
        setup_db.add_all([assignment, customer])
        setup_db.commit()

        # Verify merchant inventory creation & edit persist directly in MySQL
        item = create_inventory_item(
            setup_db,
            shop_id=shop.id,
            actor_id=merchant.id,
            payload=InventoryItemCreate(
                item_name=f"Rice_{tag}",
                unit=StockUnit.KG,
                quantity_available=Decimal("0.00"),
                price_per_unit=Decimal("2.50"),
                minimum_threshold=Decimal("5.00"),
            ),
        )
        item = update_inventory_item(
            setup_db,
            shop_id=shop.id,
            item_id=item.id,
            payload=InventoryItemUpdate(price_per_unit=Decimal("3.00")),
        )

        # Register a portal user in MySQL and check live dashboard users count
        portal_user = register_user(
            setup_db,
            UserRegisterRequest(
                full_name=f"MySQL Citizen {tag}",
                email=f"mysql.user.{tag}@ration.local",
                phone_number="9999900003",
                password="MysqlUser#2026",
                confirm_password="MysqlUser#2026",
            ),
        )
        created_ids["user_id"] = portal_user.id

        dash = get_admin_dashboard(setup_db, admin_id=admin.id)
        assert dash.users.total >= 1

        created_ids["assignment_id"] = assignment.id
        created_ids["item_id"] = item.id
        created_ids["customer_id"] = customer.id

        # Record a real MySQL stock receipt of 10.00 KG
        receipt = record_stock_receipt(
            setup_db,
            admin_id=admin.id,
            shop_id=shop.id,
            item_id=item.id,
            payload=StockReceiptCreate(
                quantity_received=Decimal("10.00"),
                reference_number=f"FCI-{tag.upper()}",
                received_date=date(2026, 12, 11),
                remarks="Concurrency test receipt",
            ),
        )
        assert receipt.quantity_received == Decimal("10.00")
    finally:
        setup_db.close()

    # Concurrent threads each attempt to distribute 7.00 KG from 10.00 KG available.
    # With MySQL InnoDB SELECT ... FOR UPDATE, exactly 1 must succeed and 1 must fail.
    def _attempt_distribution() -> tuple[str, object]:
        thread_db = SessionLocal()
        try:
            tx = record_distribution(
                thread_db,
                shop_id=created_ids["shop_id"],
                merchant_id=created_ids["merchant_id"],
                payload=DistributionCreate(
                    customer_id=created_ids["customer_id"],
                    inventory_item_id=created_ids["item_id"],
                    quantity_distributed=Decimal("7.00"),
                ),
            )
            return ("ok", tx.id)
        except HTTPException as exc:
            return ("rejected", exc.status_code)
        finally:
            thread_db.close()

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(_attempt_distribution)
            f2 = pool.submit(_attempt_distribution)
            outcomes = [f1.result(timeout=15), f2.result(timeout=15)]

        ok_count = sum(1 for status_tag, _ in outcomes if status_tag == "ok")
        rejected_count = sum(
            1 for status_tag, code in outcomes if status_tag == "rejected" and code == 400
        )
        assert ok_count == 1
        assert rejected_count == 1

        verify_db = SessionLocal()
        try:
            refreshed_item = verify_db.get(InventoryItem, created_ids["item_id"])
            assert refreshed_item is not None
            assert refreshed_item.quantity_available == Decimal("3.00")

            summary = compute_ledger_summary(verify_db, refreshed_item)
            assert summary.stock_received == Decimal("10.00")
            assert summary.distributed_stock == Decimal("7.00")
            assert summary.ledger_available_stock == Decimal("3.00")
            assert summary.is_reconciled is True
            assert summary.is_low_stock is True
        finally:
            verify_db.close()
    finally:
        # Clean up strictly the temporary records created by this test
        cleanup_db = SessionLocal()
        try:
            if "shop_id" in created_ids:
                cleanup_db.execute(
                    delete(InventoryStockMovement).where(
                        InventoryStockMovement.shop_id == created_ids["shop_id"]
                    )
                )
                cleanup_db.execute(
                    delete(DistributionTransaction).where(
                        DistributionTransaction.shop_id == created_ids["shop_id"]
                    )
                )
                cleanup_db.execute(
                    delete(StockReceipt).where(
                        StockReceipt.shop_id == created_ids["shop_id"]
                    )
                )
                cleanup_db.execute(
                    delete(Customer).where(Customer.shop_id == created_ids["shop_id"])
                )
                cleanup_db.execute(
                    delete(InventoryItem).where(
                        InventoryItem.shop_id == created_ids["shop_id"]
                    )
                )
            if "assignment_id" in created_ids:
                cleanup_db.execute(
                    delete(MerchantShopAssignment).where(
                        MerchantShopAssignment.id == created_ids["assignment_id"]
                    )
                )
            if "shop_id" in created_ids:
                cleanup_db.execute(
                    delete(RationShop).where(RationShop.id == created_ids["shop_id"])
                )
            if "merchant_id" in created_ids:
                cleanup_db.execute(
                    delete(Merchant).where(Merchant.id == created_ids["merchant_id"])
                )
            if "admin_id" in created_ids:
                cleanup_db.execute(
                    delete(Admin).where(Admin.id == created_ids["admin_id"])
                )
            if "user_id" in created_ids:
                cleanup_db.execute(
                    delete(User).where(User.id == created_ids["user_id"])
                )
            cleanup_db.commit()
        finally:
            cleanup_db.close()
