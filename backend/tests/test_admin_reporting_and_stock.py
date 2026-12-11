"""Automated tests for Admin stock receipts, adjustments, ledger reconciliation, and reporting."""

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
    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture()
def two_admin_envs(db_session: Session, client: TestClient) -> dict[str, object]:
    admin_a = Admin(
        full_name="Admin A",
        email="admin.a@ration.local",
        password_hash=hash_password("AdminPass#A1"),
    )
    admin_b = Admin(
        full_name="Admin B",
        email="admin.b@ration.local",
        password_hash=hash_password("AdminPass#B1"),
    )
    db_session.add_all([admin_a, admin_b])
    db_session.flush()

    m_a = Merchant(
        admin_id=admin_a.id,
        full_name="Merchant A",
        email="merchant.a@ration.local",
        phone_number="9876543210",
        password_hash=hash_password("MerchPass#A1"),
        account_status=AccountStatus.ACTIVE,
    )
    m_b = Merchant(
        admin_id=admin_b.id,
        full_name="Merchant B",
        email="merchant.b@ration.local",
        phone_number="9876543211",
        password_hash=hash_password("MerchPass#B1"),
        account_status=AccountStatus.SUSPENDED,
    )
    shop_a = RationShop(
        admin_id=admin_a.id,
        shop_name="Shop A",
        shop_code="SHOP_A",
        address="10 Alpha Rd",
        district="Hyderabad",
        state="Telangana",
        pincode="500001",
        contact_number="9876543210",
    )
    shop_b = RationShop(
        admin_id=admin_b.id,
        shop_name="Shop B",
        shop_code="SHOP_B",
        address="20 Beta Rd",
        district="Hyderabad",
        state="Telangana",
        pincode="500002",
        contact_number="9876543211",
    )
    db_session.add_all([m_a, m_b, shop_a, shop_b])
    db_session.flush()

    db_session.add(
        MerchantShopAssignment(
            merchant_id=m_a.id,
            shop_id=shop_a.id,
            assignment_status=AssignmentStatus.ACTIVE,
        )
    )
    db_session.commit()

    token_admin_a = client.post(
        "/api/v1/auth/admin/login",
        json={"email": admin_a.email, "password": "AdminPass#A1"},
    ).json()["access_token"]
    token_admin_b = client.post(
        "/api/v1/auth/admin/login",
        json={"email": admin_b.email, "password": "AdminPass#B1"},
    ).json()["access_token"]
    token_m_a = client.post(
        "/api/v1/auth/merchant/login",
        json={"email": m_a.email, "password": "MerchPass#A1"},
    ).json()["access_token"]

    return {
        "shop_a": shop_a,
        "shop_b": shop_b,
        "headers_admin_a": {"Authorization": f"Bearer {token_admin_a}"},
        "headers_admin_b": {"Authorization": f"Bearer {token_admin_b}"},
        "headers_m_a": {"Authorization": f"Bearer {token_m_a}"},
    }


def test_stock_receipts_adjustments_and_dashboard_reporting(
    client: TestClient,
    two_admin_envs: dict[str, object],
) -> None:
    """Verify full stock lifecycle (opening + receipt + adjustment - distribution) and reports."""
    shop_a: RationShop = two_admin_envs["shop_a"]  # type: ignore[assignment]
    shop_b: RationShop = two_admin_envs["shop_b"]  # type: ignore[assignment]
    headers_admin_a: dict[str, str] = two_admin_envs["headers_admin_a"]  # type: ignore[assignment]
    headers_admin_b: dict[str, str] = two_admin_envs["headers_admin_b"]  # type: ignore[assignment]
    headers_m_a: dict[str, str] = two_admin_envs["headers_m_a"]  # type: ignore[assignment]

    # Merchant adds item with 20.00 opening stock
    item = client.post(
        f"/api/v1/merchant/shops/{shop_a.id}/inventory",
        headers=headers_m_a,
        json={
            "item_name": "Rice",
            "unit": "KG",
            "quantity_available": "20.00",
            "price_per_unit": "3.00",
            "minimum_threshold": "50.00",
        },
    ).json()

    # Merchant cannot access Admin stock receipt endpoint (403)
    assert (
        client.post(
            f"/api/v1/admin/shops/{shop_a.id}/inventory/{item['id']}/receipts",
            headers=headers_m_a,
            json={
                "quantity_received": "80.00",
                "reference_number": "FCI-2026-001",
                "received_date": "2026-12-11",
            },
        ).status_code
        == 403
    )

    # Admin B cannot record receipt on Admin A's shop (404)
    assert (
        client.post(
            f"/api/v1/admin/shops/{shop_a.id}/inventory/{item['id']}/receipts",
            headers=headers_admin_b,
            json={
                "quantity_received": "80.00",
                "reference_number": "FCI-2026-001",
                "received_date": "2026-12-11",
            },
        ).status_code
        == 404
    )

    # Admin A records stock receipt (+80.00 -> 100.00)
    rec = client.post(
        f"/api/v1/admin/shops/{shop_a.id}/inventory/{item['id']}/receipts",
        headers=headers_admin_a,
        json={
            "quantity_received": "80.00",
            "reference_number": "fci-2026-001",
            "received_date": "2026-12-11",
            "remarks": "Depot arrival",
        },
    )
    assert rec.status_code == 201
    assert rec.json()["reference_number"] == "FCI-2026-001"

    # Duplicate reference number rejected -> 409
    assert (
        client.post(
            f"/api/v1/admin/shops/{shop_a.id}/inventory/{item['id']}/receipts",
            headers=headers_admin_a,
            json={
                "quantity_received": "10.00",
                "reference_number": "FCI-2026-001",
                "received_date": "2026-12-11",
            },
        ).status_code
        == 409
    )

    # Positive (+5.00 -> 105.00) and negative (-10.00 -> 95.00) adjustments
    assert (
        client.post(
            f"/api/v1/admin/shops/{shop_a.id}/inventory/{item['id']}/adjustments",
            headers=headers_admin_a,
            json={
                "adjustment_type": "POSITIVE_ADJUSTMENT",
                "quantity": "5.00",
                "remarks": "Weighbridge recount surplus",
            },
        ).status_code
        == 201
    )
    assert (
        client.post(
            f"/api/v1/admin/shops/{shop_a.id}/inventory/{item['id']}/adjustments",
            headers=headers_admin_a,
            json={
                "adjustment_type": "NEGATIVE_ADJUSTMENT",
                "quantity": "10.00",
                "remarks": "Damaged bag write-off",
            },
        ).status_code
        == 201
    )

    # Negative adjustment exceeding available stock rejected -> 400
    assert (
        client.post(
            f"/api/v1/admin/shops/{shop_a.id}/inventory/{item['id']}/adjustments",
            headers=headers_admin_a,
            json={
                "adjustment_type": "NEGATIVE_ADJUSTMENT",
                "quantity": "500.00",
                "remarks": "Too large",
            },
        ).status_code
        == 400
    )

    # Customer & distribution (-60.00 -> 35.00, now <= minimum_threshold 50.00!)
    customer = client.post(
        f"/api/v1/merchant/shops/{shop_a.id}/customers",
        headers=headers_m_a,
        json={
            "ration_card_number": "RC_REP_01",
            "card_type": "AAY",
            "head_of_family": "Raju Rao",
            "phone_number": "9876500010",
            "address": "11 Main Street",
            "family_members_count": 5,
        },
    ).json()
    assert (
        client.post(
            f"/api/v1/merchant/shops/{shop_a.id}/distributions",
            headers=headers_m_a,
            json={
                "customer_id": customer["id"],
                "inventory_item_id": item["id"],
                "quantity_distributed": "60.00",
            },
        ).status_code
        == 201
    )

    # Ledger formula check: 20 + 80 + 5 - 60 - 10 = 35.00
    ledger = client.get(
        f"/api/v1/admin/shops/{shop_a.id}/inventory/{item['id']}/ledger",
        headers=headers_admin_a,
    )
    assert ledger.status_code == 200
    l_data = ledger.json()
    assert Decimal(l_data["opening_stock"]) == Decimal("20.00")
    assert Decimal(l_data["stock_received"]) == Decimal("80.00")
    assert Decimal(l_data["positive_adjustments"]) == Decimal("5.00")
    assert Decimal(l_data["distributed_stock"]) == Decimal("60.00")
    assert Decimal(l_data["negative_adjustments"]) == Decimal("10.00")
    assert Decimal(l_data["ledger_available_stock"]) == Decimal("35.00")
    assert Decimal(l_data["cached_available_stock"]) == Decimal("35.00")
    assert l_data["is_low_stock"] is True
    assert l_data["is_reconciled"] is True

    # Dashboard & reports reflect real aggregated values and isolate Admin B
    dash_a = client.get("/api/v1/admin/dashboard", headers=headers_admin_a).json()
    assert dash_a["merchants"]["active"] == 1
    assert dash_a["total_ration_shops"] == 1
    assert dash_a["active_assignments"] == 1
    assert dash_a["total_inventory_items"] == 1
    assert dash_a["low_stock_items"] == 1
    assert dash_a["customers"]["active"] == 1
    assert dash_a["users"]["total"] == 0
    assert dash_a["distributions"]["total_transactions"] == 1
    assert Decimal(dash_a["distributions"]["total_quantity"]) == Decimal("60.00")
    assert Decimal(dash_a["distributions"]["total_amount"]) == Decimal("180.00")

    # Registering a new citizen user increments users.total without altering customers.total
    reg_user = client.post(
        "/api/v1/auth/user/register",
        json={
            "full_name": "Dashboard Count User",
            "email": "dash.user@ration.local",
            "phone_number": "9876540001",
            "password": "DashUser#2026",
            "confirm_password": "DashUser#2026",
        },
    )
    assert reg_user.status_code == 201
    dash_a_after = client.get("/api/v1/admin/dashboard", headers=headers_admin_a).json()
    assert dash_a_after["users"]["total"] == 1
    assert dash_a_after["users"]["active"] == 1
    assert dash_a_after["customers"]["total"] == 1

    dash_b = client.get("/api/v1/admin/dashboard", headers=headers_admin_b).json()
    assert dash_b["merchants"]["suspended"] == 1
    assert dash_b["total_inventory_items"] == 0
    assert dash_b["distributions"]["total_transactions"] == 0

    # Admin reports
    assert client.get("/api/v1/admin/reports/low-stock", headers=headers_admin_a).json()["total"] == 1
    assert client.get("/api/v1/admin/reports/stock-receipts", headers=headers_admin_a).json()["total"] == 1
    assert client.get("/api/v1/admin/reports/stock-movements", headers=headers_admin_a).json()["total"] == 5

    dist_rep = client.get("/api/v1/admin/reports/distributions", headers=headers_admin_a).json()
    assert dist_rep["records"]["total"] == 1
    assert len(dist_rep["shop_wise"]) == 1
    assert len(dist_rep["date_wise"]) == 1

    cust_rep = client.get("/api/v1/admin/reports/customers", headers=headers_admin_a).json()
    assert cust_rep["totals"]["active"] == 1

    # Admin B cannot query Admin A's shop_id in reports (404), nor can Merchant call reports (403)
    assert (
        client.get(
            "/api/v1/admin/reports/inventory",
            headers=headers_admin_b,
            params={"shop_id": shop_a.id},
        ).status_code
        == 404
    )
    assert client.get("/api/v1/admin/dashboard", headers=headers_m_a).status_code == 403
    assert client.get("/api/v1/admin/reports/inventory", headers=headers_admin_b).json()["total"] == 0
    assert shop_b.id != shop_a.id
