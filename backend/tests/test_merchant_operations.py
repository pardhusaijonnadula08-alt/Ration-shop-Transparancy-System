"""Automated tests for Merchant portal, inventory, customers, distributions, and isolation."""

from collections.abc import Generator
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import hash_password
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.admin import Admin
from app.models.assignment import AssignmentStatus, MerchantShopAssignment
from app.models.merchant import AccountStatus, Merchant
from app.models.ration_shop import RationShop

TEST_DATABASE_URL = "sqlite:///:memory:"


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    """Provide an isolated in-memory SQLite database session per test."""
    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _enable_sqlite_fk(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(
        bind=engine,
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
    )
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """FastAPI TestClient wired to the isolated test database session."""

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture()
def merchant_env(db_session: Session, client: TestClient) -> dict[str, object]:
    """Seed one admin, two merchants, three shops, and active/inactive assignments."""
    admin = Admin(
        full_name="Ops Admin",
        email="ops.admin@ration.local",
        password_hash=hash_password("AdminPass#2026"),
    )
    db_session.add(admin)
    db_session.flush()

    m1 = Merchant(
        admin_id=admin.id,
        full_name="Merchant One",
        email="m1@ration.local",
        phone_number="9876543210",
        password_hash=hash_password("MerchantPass#1"),
        account_status=AccountStatus.ACTIVE,
    )
    m2 = Merchant(
        admin_id=admin.id,
        full_name="Merchant Two",
        email="m2@ration.local",
        phone_number="9876543211",
        password_hash=hash_password("MerchantPass#2"),
        account_status=AccountStatus.ACTIVE,
    )
    shop1 = RationShop(
        admin_id=admin.id,
        shop_name="Shop One",
        shop_code="SHOP_001",
        address="10 Main St",
        district="Hyderabad",
        state="Telangana",
        pincode="500001",
        contact_number="9876543210",
    )
    shop2 = RationShop(
        admin_id=admin.id,
        shop_name="Shop Two",
        shop_code="SHOP_002",
        address="20 Market Rd",
        district="Hyderabad",
        state="Telangana",
        pincode="500002",
        contact_number="9876543211",
    )
    shop3 = RationShop(
        admin_id=admin.id,
        shop_name="Shop Three",
        shop_code="SHOP_003",
        address="30 Station Rd",
        district="Hyderabad",
        state="Telangana",
        pincode="500003",
        contact_number="9876543212",
    )
    db_session.add_all([m1, m2, shop1, shop2, shop3])
    db_session.flush()

    # m1 active on shop1, inactive on shop2; m2 active on shop3
    db_session.add_all(
        [
            MerchantShopAssignment(
                merchant_id=m1.id,
                shop_id=shop1.id,
                assignment_status=AssignmentStatus.ACTIVE,
            ),
            MerchantShopAssignment(
                merchant_id=m1.id,
                shop_id=shop2.id,
                assignment_status=AssignmentStatus.INACTIVE,
            ),
            MerchantShopAssignment(
                merchant_id=m2.id,
                shop_id=shop3.id,
                assignment_status=AssignmentStatus.ACTIVE,
            ),
        ]
    )
    db_session.commit()

    token_m1 = client.post(
        "/api/v1/auth/merchant/login",
        json={"email": m1.email, "password": "MerchantPass#1"},
    ).json()["access_token"]
    token_m2 = client.post(
        "/api/v1/auth/merchant/login",
        json={"email": m2.email, "password": "MerchantPass#2"},
    ).json()["access_token"]
    token_admin = client.post(
        "/api/v1/auth/admin/login",
        json={"email": admin.email, "password": "AdminPass#2026"},
    ).json()["access_token"]

    return {
        "admin": admin,
        "m1": m1,
        "m2": m2,
        "shop1": shop1,
        "shop2": shop2,
        "shop3": shop3,
        "headers_m1": {"Authorization": f"Bearer {token_m1}"},
        "headers_m2": {"Authorization": f"Bearer {token_m2}"},
        "headers_admin": {"Authorization": f"Bearer {token_admin}"},
    }


def test_merchant_profile_password_change_and_assigned_shop_isolation(
    client: TestClient,
    merchant_env: dict[str, object],
) -> None:
    """Verify merchant profile, password change, active-only shop list, and 403 isolation."""
    headers_m1: dict[str, str] = merchant_env["headers_m1"]  # type: ignore[assignment]
    headers_admin: dict[str, str] = merchant_env["headers_admin"]  # type: ignore[assignment]
    shop1: RationShop = merchant_env["shop1"]  # type: ignore[assignment]
    shop2: RationShop = merchant_env["shop2"]  # type: ignore[assignment]
    shop3: RationShop = merchant_env["shop3"]  # type: ignore[assignment]

    # Profile excludes password_hash
    prof = client.get("/api/v1/merchant/profile", headers=headers_m1)
    assert prof.status_code == 200
    assert prof.json()["email"] == "m1@ration.local"
    assert "password_hash" not in prof.json()

    # Admin token rejected on merchant routes
    assert client.get("/api/v1/merchant/profile", headers=headers_admin).status_code == 403
    assert client.get("/api/v1/merchant/shops").status_code == 401

    # Only shop1 (ACTIVE assignment) appears; shop2 (INACTIVE) & shop3 (m2) are excluded
    shops_resp = client.get("/api/v1/merchant/shops", headers=headers_m1)
    assert shops_resp.status_code == 200
    assert [s["id"] for s in shops_resp.json()] == [shop1.id]

    assert client.get(f"/api/v1/merchant/shops/{shop1.id}", headers=headers_m1).status_code == 200
    assert client.get(f"/api/v1/merchant/shops/{shop2.id}", headers=headers_m1).status_code == 403
    assert client.get(f"/api/v1/merchant/shops/{shop3.id}", headers=headers_m1).status_code == 403

    # Password change flow
    bad_pw = client.post(
        "/api/v1/merchant/change-password",
        headers=headers_m1,
        json={
            "current_password": "WrongPassword",
            "new_password": "NewMerchant#99",
            "confirm_password": "NewMerchant#99",
        },
    )
    assert bad_pw.status_code == 400

    mismatch = client.post(
        "/api/v1/merchant/change-password",
        headers=headers_m1,
        json={
            "current_password": "MerchantPass#1",
            "new_password": "NewMerchant#99",
            "confirm_password": "Mismatch#99",
        },
    )
    assert mismatch.status_code == 422

    ok_pw = client.post(
        "/api/v1/merchant/change-password",
        headers=headers_m1,
        json={
            "current_password": "MerchantPass#1",
            "new_password": "NewMerchant#99",
            "confirm_password": "NewMerchant#99",
        },
    )
    assert ok_pw.status_code == 200

    assert (
        client.post(
            "/api/v1/auth/merchant/login",
            json={"email": "m1@ration.local", "password": "NewMerchant#99"},
        ).status_code
        == 200
    )


def test_inventory_crud_low_stock_ledger_and_no_manual_overwrite(
    client: TestClient,
    merchant_env: dict[str, object],
) -> None:
    """Verify inventory creation, duplicate prevention, no manual stock overwrite, and ledger."""
    headers_m1: dict[str, str] = merchant_env["headers_m1"]  # type: ignore[assignment]
    headers_m2: dict[str, str] = merchant_env["headers_m2"]  # type: ignore[assignment]
    shop1: RationShop = merchant_env["shop1"]  # type: ignore[assignment]
    shop3: RationShop = merchant_env["shop3"]  # type: ignore[assignment]

    rice_resp = client.post(
        f"/api/v1/merchant/shops/{shop1.id}/inventory",
        headers=headers_m1,
        json={
            "item_name": "Rice",
            "unit": "KG",
            "quantity_available": "100.00",
            "price_per_unit": "3.00",
            "minimum_threshold": "20.00",
        },
    )
    assert rice_resp.status_code == 201
    rice = rice_resp.json()
    assert rice["is_low_stock"] is False

    sugar_resp = client.post(
        f"/api/v1/merchant/shops/{shop1.id}/inventory",
        headers=headers_m1,
        json={
            "item_name": "Sugar",
            "unit": "KG",
            "quantity_available": "5.00",
            "price_per_unit": "13.50",
            "minimum_threshold": "10.00",
        },
    )
    assert sugar_resp.status_code == 201
    assert sugar_resp.json()["is_low_stock"] is True

    # Duplicate commodity (case-insensitive) within same shop -> 409
    assert (
        client.post(
            f"/api/v1/merchant/shops/{shop1.id}/inventory",
            headers=headers_m1,
            json={
                "item_name": "rice",
                "unit": "KG",
                "quantity_available": "10.00",
                "price_per_unit": "3.00",
            },
        ).status_code
        == 409
    )

    # Low-stock endpoint filters accurately
    low_stock = client.get(f"/api/v1/merchant/shops/{shop1.id}/inventory/low-stock", headers=headers_m1)
    assert low_stock.status_code == 200
    assert low_stock.json()["total"] == 1
    assert low_stock.json()["items"][0]["item_name"] == "Sugar"

    # Reject direct quantity_available overwrite on PATCH (422)
    assert (
        client.patch(
            f"/api/v1/merchant/shops/{shop1.id}/inventory/{rice['id']}",
            headers=headers_m1,
            json={"quantity_available": "999.00"},
        ).status_code
        == 422
    )

    # Metadata update works cleanly
    upd = client.patch(
        f"/api/v1/merchant/shops/{shop1.id}/inventory/{rice['id']}",
        headers=headers_m1,
        json={"price_per_unit": "3.50", "minimum_threshold": "25.00"},
    )
    assert upd.status_code == 200
    assert Decimal(upd.json()["price_per_unit"]) == Decimal("3.50")

    # Ledger breakdown & reconciliation
    ledger = client.get(
        f"/api/v1/merchant/shops/{shop1.id}/inventory/{rice['id']}/ledger",
        headers=headers_m1,
    )
    assert ledger.status_code == 200
    assert ledger.json()["is_reconciled"] is True
    assert Decimal(ledger.json()["opening_stock"]) == Decimal("100.00")

    # Cross-shop inventory access blocked
    assert client.get(f"/api/v1/merchant/shops/{shop3.id}/inventory", headers=headers_m1).status_code == 403
    assert (
        client.get(
            f"/api/v1/merchant/shops/{shop3.id}/inventory/{rice['id']}",
            headers=headers_m2,
        ).status_code
        == 404
    )


def test_customer_crud_and_cross_shop_protection(
    client: TestClient,
    merchant_env: dict[str, object],
) -> None:
    """Verify shop-scoped customer CRUD, unique ration card, search, and isolation."""
    headers_m1: dict[str, str] = merchant_env["headers_m1"]  # type: ignore[assignment]
    headers_m2: dict[str, str] = merchant_env["headers_m2"]  # type: ignore[assignment]
    shop1: RationShop = merchant_env["shop1"]  # type: ignore[assignment]
    shop3: RationShop = merchant_env["shop3"]  # type: ignore[assignment]

    c1_resp = client.post(
        f"/api/v1/merchant/shops/{shop1.id}/customers",
        headers=headers_m1,
        json={
            "ration_card_number": "rc_2026_100",
            "card_type": "AAY",
            "head_of_family": "Lakshmi Narayana",
            "phone_number": "9876543210",
            "address": "14 Temple Street, Ward 4",
            "family_members_count": 4,
        },
    )
    assert c1_resp.status_code == 201
    c1 = c1_resp.json()
    assert c1["ration_card_number"] == "RC_2026_100"

    # Duplicate ration card number rejected across shops -> 409
    assert (
        client.post(
            f"/api/v1/merchant/shops/{shop3.id}/customers",
            headers=headers_m2,
            json={
                "ration_card_number": "RC_2026_100",
                "card_type": "PHH",
                "head_of_family": "Another Person",
                "phone_number": "9876543299",
                "address": "99 Other Street",
                "family_members_count": 3,
            },
        ).status_code
        == 409
    )

    # Search and filter
    search_resp = client.get(
        f"/api/v1/merchant/shops/{shop1.id}/customers",
        headers=headers_m1,
        params={"search": "lakshmi", "card_type": "AAY"},
    )
    assert search_resp.status_code == 200
    assert search_resp.json()["total"] == 1

    # Deactivate customer
    deact = client.patch(
        f"/api/v1/merchant/shops/{shop1.id}/customers/{c1['id']}",
        headers=headers_m1,
        json={"is_active": False},
    )
    assert deact.status_code == 200
    assert deact.json()["is_active"] is False

    # Cross-shop customer retrieval rejected with 404
    assert (
        client.get(
            f"/api/v1/merchant/shops/{shop3.id}/customers/{c1['id']}",
            headers=headers_m2,
        ).status_code
        == 404
    )


def test_ration_distribution_atomic_stock_deduction_and_security(
    client: TestClient,
    merchant_env: dict[str, object],
) -> None:
    """Verify server-side pricing, stock deduction, ledger entry, and invalid cases."""
    headers_m1: dict[str, str] = merchant_env["headers_m1"]  # type: ignore[assignment]
    headers_m2: dict[str, str] = merchant_env["headers_m2"]  # type: ignore[assignment]
    shop1: RationShop = merchant_env["shop1"]  # type: ignore[assignment]
    shop3: RationShop = merchant_env["shop3"]  # type: ignore[assignment]

    item = client.post(
        f"/api/v1/merchant/shops/{shop1.id}/inventory",
        headers=headers_m1,
        json={
            "item_name": "Wheat",
            "unit": "KG",
            "quantity_available": "25.00",
            "price_per_unit": "2.50",
            "minimum_threshold": "10.00",
        },
    ).json()

    customer = client.post(
        f"/api/v1/merchant/shops/{shop1.id}/customers",
        headers=headers_m1,
        json={
            "ration_card_number": "RC_DIST_01",
            "card_type": "PHH",
            "head_of_family": "Anita Sharma",
            "phone_number": "9876500001",
            "address": "42 Gandhi Nagar",
            "family_members_count": 3,
        },
    ).json()

    shop3_customer = client.post(
        f"/api/v1/merchant/shops/{shop3.id}/customers",
        headers=headers_m2,
        json={
            "ration_card_number": "RC_SHOP3_01",
            "card_type": "PHH",
            "head_of_family": "Other Shop Customer",
            "phone_number": "9876500002",
            "address": "88 Station Rd",
            "family_members_count": 2,
        },
    ).json()

    # Reject client-supplied price or total_amount (422)
    assert (
        client.post(
            f"/api/v1/merchant/shops/{shop1.id}/distributions",
            headers=headers_m1,
            json={
                "customer_id": customer["id"],
                "inventory_item_id": item["id"],
                "quantity_distributed": "5.00",
                "unit_price": "0.01",
            },
        ).status_code
        == 422
    )

    # Valid distribution: 16.00 KG * 2.50 = 40.00; remaining stock 9.00 <= threshold 10.00 -> low stock
    dist_resp = client.post(
        f"/api/v1/merchant/shops/{shop1.id}/distributions",
        headers=headers_m1,
        json={
            "customer_id": customer["id"],
            "inventory_item_id": item["id"],
            "quantity_distributed": "16.00",
            "remarks": "December quota",
        },
    )
    assert dist_resp.status_code == 201
    tx = dist_resp.json()
    assert Decimal(tx["unit_price"]) == Decimal("2.50")
    assert Decimal(tx["total_amount"]) == Decimal("40.00")
    assert "phone_number" not in tx
    assert "address" not in tx

    # Inventory updated and reconciled with ledger
    updated_item = client.get(
        f"/api/v1/merchant/shops/{shop1.id}/inventory/{item['id']}",
        headers=headers_m1,
    ).json()
    assert Decimal(updated_item["quantity_available"]) == Decimal("9.00")
    assert updated_item["is_low_stock"] is True

    ledger = client.get(
        f"/api/v1/merchant/shops/{shop1.id}/inventory/{item['id']}/ledger",
        headers=headers_m1,
    ).json()
    assert Decimal(ledger["distributed_stock"]) == Decimal("16.00")
    assert Decimal(ledger["ledger_available_stock"]) == Decimal("9.00")
    assert ledger["is_reconciled"] is True

    # Reject exceeding available stock (10.00 > 9.00) -> 400
    over_resp = client.post(
        f"/api/v1/merchant/shops/{shop1.id}/distributions",
        headers=headers_m1,
        json={
            "customer_id": customer["id"],
            "inventory_item_id": item["id"],
            "quantity_distributed": "10.00",
        },
    )
    assert over_resp.status_code == 400

    # Reject cross-shop customer -> 404
    assert (
        client.post(
            f"/api/v1/merchant/shops/{shop1.id}/distributions",
            headers=headers_m1,
            json={
                "customer_id": shop3_customer["id"],
                "inventory_item_id": item["id"],
                "quantity_distributed": "1.00",
            },
        ).status_code
        == 404
    )

    # Reject inactive customer -> 400
    client.patch(
        f"/api/v1/merchant/shops/{shop1.id}/customers/{customer['id']}",
        headers=headers_m1,
        json={"is_active": False},
    )
    assert (
        client.post(
            f"/api/v1/merchant/shops/{shop1.id}/distributions",
            headers=headers_m1,
            json={
                "customer_id": customer["id"],
                "inventory_item_id": item["id"],
                "quantity_distributed": "1.00",
            },
        ).status_code
        == 400
    )

    # History & invalid date range check
    hist = client.get(f"/api/v1/merchant/shops/{shop1.id}/distributions", headers=headers_m1)
    assert hist.status_code == 200
    assert hist.json()["total"] == 1
    assert (
        client.get(
            f"/api/v1/merchant/shops/{shop1.id}/distributions",
            headers=headers_m1,
            params={"from_date": "2026-12-31", "to_date": "2026-12-01"},
        ).status_code
        == 400
    )


def test_distribution_optional_remarks_null_empty_max_length_and_stock_integrity(
    client: TestClient,
    merchant_env: dict[str, object],
) -> None:
    """Regression test: omitted, null, empty, valid, and oversized remarks without HTTP 500."""
    headers_m1: dict[str, str] = merchant_env["headers_m1"]  # type: ignore[assignment]
    headers_admin: dict[str, str] = merchant_env["headers_admin"]  # type: ignore[assignment]
    shop1: RationShop = merchant_env["shop1"]  # type: ignore[assignment]

    item = client.post(
        f"/api/v1/merchant/shops/{shop1.id}/inventory",
        headers=headers_m1,
        json={
            "item_name": "Kerosene",
            "unit": "LITRE",
            "quantity_available": "20.00",
            "price_per_unit": "30.00",
            "minimum_threshold": "5.00",
        },
    ).json()

    # Verify Admin stock receipt (which shares RemarksField) also accepts remarks=None cleanly
    rec = client.post(
        f"/api/v1/admin/shops/{shop1.id}/inventory/{item['id']}/receipts",
        headers=headers_admin,
        json={
            "quantity_received": "10.00",
            "reference_number": "IOC-2026-NULLREM",
            "received_date": "2026-12-11",
            "remarks": None,
        },
    )
    assert rec.status_code == 201
    assert rec.json()["remarks"] is None

    customer = client.post(
        f"/api/v1/merchant/shops/{shop1.id}/customers",
        headers=headers_m1,
        json={
            "ration_card_number": "RC_REMARK_01",
            "card_type": "PHH",
            "head_of_family": "Meena Kumari",
            "phone_number": "9876543201",
            "address": "15 Market Lane",
            "family_members_count": 3,
        },
    ).json()

    # 1. Distribution with remarks omitted
    r_omit = client.post(
        f"/api/v1/merchant/shops/{shop1.id}/distributions",
        headers=headers_m1,
        json={
            "customer_id": customer["id"],
            "inventory_item_id": item["id"],
            "quantity_distributed": "5.00",
        },
    )
    assert r_omit.status_code == 201
    assert r_omit.json()["remarks"] is None

    # 2. Distribution with remarks explicitly set to null (exact frontend payload behavior)
    r_null = client.post(
        f"/api/v1/merchant/shops/{shop1.id}/distributions",
        headers=headers_m1,
        json={
            "customer_id": customer["id"],
            "inventory_item_id": item["id"],
            "quantity_distributed": "5.00",
            "remarks": None,
        },
    )
    assert r_null.status_code == 201
    assert r_null.json()["remarks"] is None

    # 3. Distribution with empty/whitespace remarks -> normalized to None
    r_empty = client.post(
        f"/api/v1/merchant/shops/{shop1.id}/distributions",
        headers=headers_m1,
        json={
            "customer_id": customer["id"],
            "inventory_item_id": item["id"],
            "quantity_distributed": "5.00",
            "remarks": "   ",
        },
    )
    assert r_empty.status_code == 201
    assert r_empty.json()["remarks"] is None

    # 4. Distribution with valid remarks -> stripped and stored
    r_valid = client.post(
        f"/api/v1/merchant/shops/{shop1.id}/distributions",
        headers=headers_m1,
        json={
            "customer_id": customer["id"],
            "inventory_item_id": item["id"],
            "quantity_distributed": "5.00",
            "remarks": "  Monthly entitlement  ",
        },
    )
    assert r_valid.status_code == 201
    assert r_valid.json()["remarks"] == "Monthly entitlement"
    assert Decimal(r_valid.json()["total_amount"]) == Decimal("150.00")

    # 5. Distribution with remarks exceeding max_length (255) -> HTTP 422 (never HTTP 500)
    r_too_long = client.post(
        f"/api/v1/merchant/shops/{shop1.id}/distributions",
        headers=headers_m1,
        json={
            "customer_id": customer["id"],
            "inventory_item_id": item["id"],
            "quantity_distributed": "1.00",
            "remarks": "x" * 256,
        },
    )
    assert r_too_long.status_code == 422

    # 6. Verify accurate stock deduction (20 opening + 10 receipt - 4 * 5 distributed = 10.00 left)
    updated = client.get(
        f"/api/v1/merchant/shops/{shop1.id}/inventory/{item['id']}",
        headers=headers_m1,
    ).json()
    assert Decimal(updated["quantity_available"]) == Decimal("10.00")

    # 7. Insufficient stock rejection (11.00 > 10.00 -> HTTP 400)
    r_insuff = client.post(
        f"/api/v1/merchant/shops/{shop1.id}/distributions",
        headers=headers_m1,
        json={
            "customer_id": customer["id"],
            "inventory_item_id": item["id"],
            "quantity_distributed": "11.00",
            "remarks": None,
        },
    )
    assert r_insuff.status_code == 400
