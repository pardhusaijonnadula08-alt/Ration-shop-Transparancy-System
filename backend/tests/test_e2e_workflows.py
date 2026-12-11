"""End-to-end full-stack workflow tests covering Admin setup, Merchant ops, Stock Ledger, Reporting, and RBAC."""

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


def test_complete_end_to_end_system_workflows(
    client: TestClient,
    db_session: Session,
) -> None:
    """Exercise Admin setup, Merchant operations, stock ledger, reporting, and security boundaries."""
    admin = Admin(
        full_name="System Admin",
        email="sys.admin@ration.local",
        password_hash=hash_password("SysAdmin#2026"),
    )
    db_session.add(admin)
    db_session.commit()

    # Workflow 1: Admin logs in, creates merchant + shop, creates assignment
    admin_login = client.post(
        "/api/v1/auth/admin/login",
        json={"email": "sys.admin@ration.local", "password": "SysAdmin#2026"},
    )
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    merchant_resp = client.post(
        "/api/v1/admin/merchants",
        headers=admin_headers,
        json={
            "full_name": "Kiran Rao",
            "email": "kiran.rao@ration.local",
            "phone_number": "9876543210",
            "password": "Merchant#2026",
            "account_status": "ACTIVE",
        },
    )
    assert merchant_resp.status_code == 201
    merchant = merchant_resp.json()
    assert "password_hash" not in merchant

    shop_resp = client.post(
        "/api/v1/admin/shops",
        headers=admin_headers,
        json={
            "shop_name": "FPS Secunderabad North",
            "shop_code": "fps_sec_01",
            "address": "12 Market Street, Trimulgherry",
            "district": "Hyderabad",
            "state": "Telangana",
            "pincode": "500015",
            "contact_number": "9876543211",
        },
    )
    assert shop_resp.status_code == 201
    shop = shop_resp.json()
    assert shop["shop_code"] == "FPS_SEC_01"

    assign_resp = client.post(
        "/api/v1/admin/assignments",
        headers=admin_headers,
        json={"merchant_id": merchant["id"], "shop_id": shop["id"]},
    )
    assert assign_resp.status_code == 201
    assignment = assign_resp.json()
    assert assignment["assignment_status"] == "ACTIVE"

    # Workflow 2: Merchant logs in -> views assigned shop -> adds commodity -> Admin sends receipt -> Customer + Distribution
    merch_login = client.post(
        "/api/v1/auth/merchant/login",
        json={"email": "kiran.rao@ration.local", "password": "Merchant#2026"},
    )
    assert merch_login.status_code == 200
    merch_headers = {"Authorization": f"Bearer {merch_login.json()['access_token']}"}

    assigned_shops = client.get("/api/v1/merchant/shops", headers=merch_headers)
    assert assigned_shops.status_code == 200
    assert [s["id"] for s in assigned_shops.json()] == [shop["id"]]

    item_resp = client.post(
        f"/api/v1/merchant/shops/{shop['id']}/inventory",
        headers=merch_headers,
        json={
            "item_name": "Rice",
            "unit": "KG",
            "quantity_available": "20.00",
            "price_per_unit": "3.00",
            "minimum_threshold": "70.00",
        },
    )
    assert item_resp.status_code == 201
    item = item_resp.json()

    receipt_resp = client.post(
        f"/api/v1/admin/shops/{shop['id']}/inventory/{item['id']}/receipts",
        headers=admin_headers,
        json={
            "quantity_received": "80.00",
            "reference_number": "FCI-2026-E2E",
            "received_date": "2026-12-11",
            "remarks": "Monthly depot arrival",
        },
    )
    assert receipt_resp.status_code == 201

    cust_resp = client.post(
        f"/api/v1/merchant/shops/{shop['id']}/customers",
        headers=merch_headers,
        json={
            "ration_card_number": "RC_E2E_001",
            "card_type": "AAY",
            "head_of_family": "Sita Devi",
            "phone_number": "9876500111",
            "address": "44 Old Basti Road",
            "family_members_count": 4,
        },
    )
    assert cust_resp.status_code == 201
    customer = cust_resp.json()

    dist_resp = client.post(
        f"/api/v1/merchant/shops/{shop['id']}/distributions",
        headers=merch_headers,
        json={
            "customer_id": customer["id"],
            "inventory_item_id": item["id"],
            "quantity_distributed": "35.00",
            "remarks": "Monthly quota",
        },
    )
    assert dist_resp.status_code == 201
    tx = dist_resp.json()
    assert Decimal(tx["unit_price"]) == Decimal("3.00")
    assert Decimal(tx["total_amount"]) == Decimal("105.00")

    # Stock dropped from 100.00 to 65.00 (<= 70.00 threshold -> low stock!)
    ledger_resp = client.get(
        f"/api/v1/merchant/shops/{shop['id']}/inventory/{item['id']}/ledger",
        headers=merch_headers,
    )
    assert ledger_resp.status_code == 200
    ledger = ledger_resp.json()
    assert Decimal(ledger["ledger_available_stock"]) == Decimal("65.00")
    assert ledger["is_low_stock"] is True
    assert ledger["is_reconciled"] is True

    # Workflow 3: Admin dashboard, low-stock, movement ledger, and reports
    dashboard = client.get("/api/v1/admin/dashboard", headers=admin_headers)
    assert dashboard.status_code == 200
    dash = dashboard.json()
    assert dash["merchants"]["active"] == 1
    assert dash["total_ration_shops"] == 1
    assert dash["low_stock_items"] == 1
    assert dash["distributions"]["total_transactions"] == 1
    assert Decimal(dash["distributions"]["total_amount"]) == Decimal("105.00")

    # Workflow 4: Security isolation checks
    # Admin cannot use merchant endpoints, Merchant cannot use admin endpoints
    assert client.get("/api/v1/merchant/profile", headers=admin_headers).status_code == 403
    assert client.get("/api/v1/admin/dashboard", headers=merch_headers).status_code == 403

    # Deactivating assignment immediately blocks merchant access to shop operations
    deact_assign = client.patch(
        f"/api/v1/admin/assignments/{assignment['id']}/deactivate",
        headers=admin_headers,
    )
    assert deact_assign.status_code == 200
    assert (
        client.get(
            f"/api/v1/merchant/shops/{shop['id']}/inventory",
            headers=merch_headers,
        ).status_code
        == 403
    )
