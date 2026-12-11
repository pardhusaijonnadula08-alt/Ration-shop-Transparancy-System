"""Automated tests for USER registration, auth, RBAC isolation, and read-only transparency."""

from collections.abc import Generator
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import decode_access_token, hash_password, UserRole
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.admin import Admin
from app.models.assignment import AssignmentStatus, MerchantShopAssignment
from app.models.merchant import AccountStatus, Merchant
from app.models.ration_shop import RationShop
from app.models.user import User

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
def populated_system(db_session: Session, client: TestClient) -> dict[str, object]:
    """Seed Admin, Merchant, active & unassigned shops, receipt, customer, and distribution."""
    admin = Admin(
        full_name="System Admin",
        email="admin.userportal@ration.local",
        password_hash=hash_password("AdminPass#2026"),
    )
    db_session.add(admin)
    db_session.flush()

    merchant = Merchant(
        admin_id=admin.id,
        full_name="Private Merchant Name",
        email="private.merchant@ration.local",
        phone_number="9876543200",
        password_hash=hash_password("MerchantPass#1"),
        account_status=AccountStatus.ACTIVE,
    )
    active_shop = RationShop(
        admin_id=admin.id,
        shop_name="FPS Banjara Hills",
        shop_code="FPS_BNJ_01",
        address="10 Road No 12",
        district="Hyderabad",
        state="Telangana",
        pincode="500034",
        contact_number="9876500100",
    )
    unassigned_shop = RationShop(
        admin_id=admin.id,
        shop_name="FPS Jubilee Depot",
        shop_code="FPS_JBL_02",
        address="20 Jubilee Checkpost",
        district="Rangareddy",
        state="Telangana",
        pincode="500033",
        contact_number="9876500200",
    )
    db_session.add_all([merchant, active_shop, unassigned_shop])
    db_session.flush()

    db_session.add(
        MerchantShopAssignment(
            merchant_id=merchant.id,
            shop_id=active_shop.id,
            assignment_status=AssignmentStatus.ACTIVE,
        )
    )
    db_session.commit()

    admin_token = client.post(
        "/api/v1/auth/admin/login",
        json={"email": admin.email, "password": "AdminPass#2026"},
    ).json()["access_token"]
    merch_token = client.post(
        "/api/v1/auth/merchant/login",
        json={"email": merchant.email, "password": "MerchantPass#1"},
    ).json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    merch_headers = {"Authorization": f"Bearer {merch_token}"}

    # Merchant creates commodity with opening stock 25.00
    rice = client.post(
        f"/api/v1/merchant/shops/{active_shop.id}/inventory",
        headers=merch_headers,
        json={
            "item_name": "Fortified Rice",
            "unit": "KG",
            "quantity_available": "25.00",
            "price_per_unit": "3.00",
            "minimum_threshold": "60.00",
        },
    ).json()

    # Admin records physical stock receipt (+50.00 -> 75.00)
    assert (
        client.post(
            f"/api/v1/admin/shops/{active_shop.id}/inventory/{rice['id']}/receipts",
            headers=admin_headers,
            json={
                "quantity_received": "50.00",
                "reference_number": "FCI-2026-USR01",
                "received_date": "2026-12-11",
                "remarks": "Monthly depot arrival",
            },
        ).status_code
        == 201
    )

    # Merchant registers beneficiary customer & records distribution (-30.00 -> 45.00, low stock!)
    customer = client.post(
        f"/api/v1/merchant/shops/{active_shop.id}/customers",
        headers=merch_headers,
        json={
            "ration_card_number": "RC_PRIVATE_999",
            "card_type": "AAY",
            "head_of_family": "Secret Citizen Name",
            "phone_number": "9998887776",
            "address": "Private House Address 7",
            "family_members_count": 4,
        },
    ).json()

    assert (
        client.post(
            f"/api/v1/merchant/shops/{active_shop.id}/distributions",
            headers=merch_headers,
            json={
                "customer_id": customer["id"],
                "inventory_item_id": rice["id"],
                "quantity_distributed": "30.00",
                "remarks": "Monthly quota",
            },
        ).status_code
        == 201
    )

    return {
        "admin_headers": admin_headers,
        "merch_headers": merch_headers,
        "active_shop": active_shop,
        "unassigned_shop": unassigned_shop,
        "rice": rice,
    }


def test_user_registration_duplicate_rejection_login_profile_password_and_logout(
    client: TestClient,
    db_session: Session,
) -> None:
    """Verify public registration enforces USER role, hashes passwords, and handles login/logout."""
    # Attempt to pass role=ADMIN or extra fields must be rejected (422)
    tampered = client.post(
        "/api/v1/auth/user/register",
        json={
            "full_name": "Citizen Attempt",
            "email": "citizen1@example.com",
            "phone_number": "9876543210",
            "password": "UserPass#2026",
            "confirm_password": "UserPass#2026",
            "role": "ADMIN",
        },
    )
    assert tampered.status_code == 422

    # Mismatched password confirmation rejected (422)
    mismatch = client.post(
        "/api/v1/auth/user/register",
        json={
            "full_name": "Citizen One",
            "email": "citizen1@example.com",
            "phone_number": "9876543210",
            "password": "UserPass#2026",
            "confirm_password": "Different#2026",
        },
    )
    assert mismatch.status_code == 422

    # Valid registration succeeds with 201 Created and assigns USER role
    reg = client.post(
        "/api/v1/auth/user/register",
        json={
            "full_name": "  Ananya   Sharma ",
            "email": "  ANANYA@Example.COM ",
            "phone_number": "9876543210",
            "password": "UserPass#2026",
            "confirm_password": "UserPass#2026",
        },
    )
    assert reg.status_code == 201
    reg_body = reg.json()
    assert reg_body["full_name"] == "Ananya Sharma"
    assert reg_body["email"] == "ananya@example.com"
    assert reg_body["role"] == "USER"
    assert "password_hash" not in reg_body

    db_user = db_session.get(User, reg_body["id"])
    assert db_user is not None
    assert db_user.password_hash != "UserPass#2026"
    assert db_user.password_hash.startswith("$2")

    # Duplicate email rejected (409 Conflict)
    dup = client.post(
        "/api/v1/auth/user/register",
        json={
            "full_name": "Duplicate User",
            "email": "ananya@example.com",
            "phone_number": "9876543211",
            "password": "UserPass#2026",
            "confirm_password": "UserPass#2026",
        },
    )
    assert dup.status_code == 409

    # Login succeeds and issues USER JWT
    login = client.post(
        "/api/v1/auth/user/login",
        json={"email": "ananya@example.com", "password": "UserPass#2026"},
    )
    assert login.status_code == 200
    token_data = login.json()
    assert token_data["role"] == "USER"
    decoded = decode_access_token(token_data["access_token"])
    assert decoded.role == UserRole.USER
    user_headers = {"Authorization": f"Bearer {token_data['access_token']}"}

    # /auth/me & /user/profile both work
    me = client.get("/api/v1/auth/me", headers=user_headers)
    assert me.status_code == 200
    assert me.json()["role"] == "USER"

    prof = client.get("/api/v1/user/profile", headers=user_headers)
    assert prof.status_code == 200
    assert prof.json()["email"] == "ananya@example.com"
    assert "password_hash" not in prof.json()

    # Password change flow
    bad_pw = client.post(
        "/api/v1/user/change-password",
        headers=user_headers,
        json={
            "current_password": "WrongPassword",
            "new_password": "NewUserPass#2027",
            "confirm_password": "NewUserPass#2027",
        },
    )
    assert bad_pw.status_code == 400

    ok_pw = client.post(
        "/api/v1/user/change-password",
        headers=user_headers,
        json={
            "current_password": "UserPass#2026",
            "new_password": "NewUserPass#2027",
            "confirm_password": "NewUserPass#2027",
        },
    )
    assert ok_pw.status_code == 200

    assert (
        client.post(
            "/api/v1/auth/user/login",
            json={"email": "ananya@example.com", "password": "NewUserPass#2027"},
        ).status_code
        == 200
    )

    # Logout acknowledgement works
    logout_resp = client.post("/api/v1/auth/user/logout", headers=user_headers)
    assert logout_resp.status_code == 200
    assert "logged out" in logout_resp.json()["message"].lower()


def test_user_dashboard_shops_commodities_simplified_and_privacy(
    client: TestClient,
    populated_system: dict[str, object],
) -> None:
    """Verify simplified USER dashboard, shops, ledger-backed commodities, and zero transparency/low-stock leaks."""
    client.post(
        "/api/v1/auth/user/register",
        json={
            "full_name": "Citizen Viewer",
            "email": "viewer@example.com",
            "phone_number": "9876501234",
            "password": "ViewerPass#2026",
            "confirm_password": "ViewerPass#2026",
        },
    )
    user_token = client.post(
        "/api/v1/auth/user/login",
        json={"email": "viewer@example.com", "password": "ViewerPass#2026"},
    ).json()["access_token"]
    user_headers = {"Authorization": f"Bearer {user_token}"}

    active_shop: RationShop = populated_system["active_shop"]  # type: ignore[assignment]

    # Dashboard reflects 2 shops (1 active), 1 commodity, and zero low-stock/transparency widgets
    dash_resp = client.get("/api/v1/user/dashboard", headers=user_headers)
    assert dash_resp.status_code == 200
    dash = dash_resp.json()
    assert dash["total_shops"] == 2
    assert dash["active_shops"] == 1
    assert dash["total_commodities"] == 1
    assert dash["in_stock_commodities"] == 1
    assert "low_stock_items" not in dash
    assert "low_stock_highlights" not in dash
    assert "recent_distributions" not in dash

    # Ensure zero private merchant/beneficiary PII leaked in dashboard
    dash_str = str(dash)
    assert "Private Merchant Name" not in dash_str
    assert "private.merchant@ration.local" not in dash_str
    assert "Secret Citizen Name" not in dash_str
    assert "RC_PRIVATE_999" not in dash_str

    # Removed transparency report endpoint returns 404
    assert (
        client.get("/api/v1/user/reports/transparency", headers=user_headers).status_code
        == 404
    )

    # Shop listing supports active_only filter
    all_shops = client.get("/api/v1/user/shops", headers=user_headers)
    assert all_shops.status_code == 200
    assert all_shops.json()["total"] == 2
    assert "admin_id" not in all_shops.json()["items"][0]

    only_active = client.get(
        "/api/v1/user/shops",
        headers=user_headers,
        params={"active_only": "true"},
    )
    assert only_active.status_code == 200
    assert only_active.json()["total"] == 1
    assert only_active.json()["items"][0]["id"] == active_shop.id

    # Shop detail + shop inventory calculate exact ledger stock (25 + 50 - 30 = 45.00)
    # without exposing ledger movements, thresholds, or low-stock alert flags
    detail = client.get(f"/api/v1/user/shops/{active_shop.id}", headers=user_headers)
    assert detail.status_code == 200
    detail_data = detail.json()
    assert "recent_distributions" not in detail_data
    assert len(detail_data["commodities"]) == 1
    rice_entry = detail_data["commodities"][0]
    assert Decimal(rice_entry["available_stock"]) == Decimal("45.00")
    assert Decimal(rice_entry["price_per_unit"]) == Decimal("3.00")
    assert rice_entry["is_available"] is True
    assert "is_low_stock" not in rice_entry
    assert "opening_stock" not in rice_entry
    assert "stock_received" not in rice_entry

    # Commodities search endpoint
    comm = client.get(
        "/api/v1/user/commodities",
        headers=user_headers,
        params={"search": "Fortified", "in_stock_only": "true"},
    )
    assert comm.status_code == 200
    assert comm.json()["total"] == 1
    assert Decimal(comm.json()["items"][0]["available_stock"]) == Decimal("45.00")


def test_user_rbac_isolation_and_write_protection(
    client: TestClient,
    populated_system: dict[str, object],
) -> None:
    """Ensure USER receives 403 on all Admin/Merchant routes and Admin/Merchant stay working."""
    client.post(
        "/api/v1/auth/user/register",
        json={
            "full_name": "RBAC Citizen",
            "email": "rbac.user@example.com",
            "phone_number": "9876509876",
            "password": "RbacUser#2026",
            "confirm_password": "RbacUser#2026",
        },
    )
    user_token = client.post(
        "/api/v1/auth/user/login",
        json={"email": "rbac.user@example.com", "password": "RbacUser#2026"},
    ).json()["access_token"]
    user_headers = {"Authorization": f"Bearer {user_token}"}

    active_shop: RationShop = populated_system["active_shop"]  # type: ignore[assignment]
    rice: dict = populated_system["rice"]  # type: ignore[assignment]
    admin_headers: dict[str, str] = populated_system["admin_headers"]  # type: ignore[assignment]
    merch_headers: dict[str, str] = populated_system["merch_headers"]  # type: ignore[assignment]

    # USER blocked (403) from Admin endpoints
    assert client.get("/api/v1/auth/admin/test", headers=user_headers).status_code == 403
    assert client.get("/api/v1/admin/dashboard", headers=user_headers).status_code == 403
    assert client.get("/api/v1/admin/merchants", headers=user_headers).status_code == 403
    assert (
        client.post(
            f"/api/v1/admin/shops/{active_shop.id}/inventory/{rice['id']}/receipts",
            headers=user_headers,
            json={
                "quantity_received": "10.00",
                "reference_number": "FCI-UNAUTH-01",
                "received_date": "2026-12-11",
            },
        ).status_code
        == 403
    )

    # USER blocked (403) from Merchant endpoints and cannot modify inventory/stock
    assert client.get("/api/v1/auth/merchant/test", headers=user_headers).status_code == 403
    assert client.get("/api/v1/merchant/profile", headers=user_headers).status_code == 403
    assert (
        client.post(
            f"/api/v1/merchant/shops/{active_shop.id}/inventory",
            headers=user_headers,
            json={
                "item_name": "Wheat",
                "unit": "KG",
                "quantity_available": "10.00",
                "price_per_unit": "2.00",
            },
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/merchant/shops/{active_shop.id}/inventory/{rice['id']}",
            headers=user_headers,
            json={"price_per_unit": "1.00"},
        ).status_code
        == 403
    )

    # User-only route blocks Admin/Merchant tokens (403) and missing tokens (401)
    assert client.get("/api/v1/user/dashboard").status_code == 401
    assert client.get("/api/v1/user/dashboard", headers=admin_headers).status_code == 403
    assert client.get("/api/v1/user/dashboard", headers=merch_headers).status_code == 403

    # Existing Admin & Merchant automated stock calculation remains unaffected (200)
    admin_ledger = client.get(
        f"/api/v1/admin/shops/{active_shop.id}/inventory/{rice['id']}/ledger",
        headers=admin_headers,
    )
    assert admin_ledger.status_code == 200
    assert Decimal(admin_ledger.json()["ledger_available_stock"]) == Decimal("45.00")
    assert admin_ledger.json()["is_reconciled"] is True
