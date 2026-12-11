"""Automated tests for Phase 4 Admin Management APIs (merchants, shops, assignments, ownership, RBAC)."""

from collections.abc import Generator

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
def two_admins(db_session: Session, client: TestClient) -> dict[str, object]:
    """Seed two independent admins and return their records and Bearer headers."""
    admin_a = Admin(
        full_name="Admin Alpha",
        email="admin.alpha@ration.local",
        password_hash=hash_password("AlphaPass#2026"),
    )
    admin_b = Admin(
        full_name="Admin Beta",
        email="admin.beta@ration.local",
        password_hash=hash_password("BetaPass#2026"),
    )
    db_session.add_all([admin_a, admin_b])
    db_session.commit()

    token_a = client.post(
        "/api/v1/auth/admin/login",
        json={"email": admin_a.email, "password": "AlphaPass#2026"},
    ).json()["access_token"]
    token_b = client.post(
        "/api/v1/auth/admin/login",
        json={"email": admin_b.email, "password": "BetaPass#2026"},
    ).json()["access_token"]

    return {
        "admin_a": admin_a,
        "admin_b": admin_b,
        "headers_a": {"Authorization": f"Bearer {token_a}"},
        "headers_b": {"Authorization": f"Bearer {token_b}"},
    }


def _create_merchant(
    client: TestClient,
    headers: dict[str, str],
    *,
    full_name: str = "Ramesh Kumar",
    email: str = "ramesh@ration.local",
    phone_number: str = "9876543210",
    password: str = "MerchantPass#1",
) -> dict:
    resp = client.post(
        "/api/v1/admin/merchants",
        headers=headers,
        json={
            "full_name": full_name,
            "email": email,
            "phone_number": phone_number,
            "password": password,
        },
    )
    assert resp.status_code == 201
    return resp.json()


def _create_shop(
    client: TestClient,
    headers: dict[str, str],
    *,
    shop_name: str = "FPS Ward 10",
    shop_code: str = "FPS_010",
    district: str = "Hyderabad",
    state: str = "Telangana",
    pincode: str = "500001",
) -> dict:
    resp = client.post(
        "/api/v1/admin/shops",
        headers=headers,
        json={
            "shop_name": shop_name,
            "shop_code": shop_code,
            "address": "10 Main Street, Ward 10",
            "district": district,
            "state": state,
            "pincode": pincode,
            "contact_number": "9876543210",
        },
    )
    assert resp.status_code == 201
    return resp.json()


def test_merchant_crud_hashing_and_status_lifecycle(
    client: TestClient,
    two_admins: dict[str, object],
) -> None:
    """Verify merchant creation, password hashing, filtering, updates, and status transitions."""
    admin_a: Admin = two_admins["admin_a"]  # type: ignore[assignment]
    headers_a: dict[str, str] = two_admins["headers_a"]  # type: ignore[assignment]

    created = _create_merchant(client, headers_a, email="  Ramesh@Ration.Local ")
    assert created["admin_id"] == admin_a.id
    assert created["email"] == "ramesh@ration.local"
    assert created["account_status"] == "ACTIVE"
    assert "password_hash" not in created

    # Created merchant can log in with initial password
    login_resp = client.post(
        "/api/v1/auth/merchant/login",
        json={"email": "ramesh@ration.local", "password": "MerchantPass#1"},
    )
    assert login_resp.status_code == 200
    merchant_token = login_resp.json()["access_token"]

    # Duplicate email returns 409 Conflict
    dup_resp = client.post(
        "/api/v1/admin/merchants",
        headers=headers_a,
        json={
            "full_name": "Duplicate",
            "email": "ramesh@ration.local",
            "phone_number": "9876543219",
            "password": "MerchantPass#2",
        },
    )
    assert dup_resp.status_code == 409

    # Invalid password lengths rejected
    for bad_pw in ("short", "A" * 73):
        bad_resp = client.post(
            "/api/v1/admin/merchants",
            headers=headers_a,
            json={
                "full_name": "Invalid Pw",
                "email": "invalidpw@ration.local",
                "phone_number": "9876543218",
                "password": bad_pw,
            },
        )
        assert bad_resp.status_code == 422

    # List & retrieve
    list_resp = client.get(
        "/api/v1/admin/merchants",
        headers=headers_a,
        params={"search": "ramesh", "account_status": "ACTIVE"},
    )
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1

    get_resp = client.get(f"/api/v1/admin/merchants/{created['id']}", headers=headers_a)
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == created["id"]

    # Update profile & password
    patch_resp = client.patch(
        f"/api/v1/admin/merchants/{created['id']}",
        headers=headers_a,
        json={"full_name": "Ramesh Updated", "password": "NewMerchantPass#2"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["full_name"] == "Ramesh Updated"
    assert "password_hash" not in patch_resp.json()

    assert (
        client.post(
            "/api/v1/auth/merchant/login",
            json={"email": "ramesh@ration.local", "password": "NewMerchantPass#2"},
        ).status_code
        == 200
    )

    # Deactivate, suspend, and activate lifecycle
    deact_resp = client.patch(
        f"/api/v1/admin/merchants/{created['id']}/deactivate",
        headers=headers_a,
    )
    assert deact_resp.status_code == 200
    assert deact_resp.json()["account_status"] == "INACTIVE"
    assert (
        client.get(
            "/api/v1/auth/merchant/test",
            headers={"Authorization": f"Bearer {merchant_token}"},
        ).status_code
        == 403
    )

    # Redundant deactivate returns 400
    assert (
        client.patch(
            f"/api/v1/admin/merchants/{created['id']}/deactivate",
            headers=headers_a,
        ).status_code
        == 400
    )

    susp_resp = client.patch(
        f"/api/v1/admin/merchants/{created['id']}/suspend",
        headers=headers_a,
    )
    assert susp_resp.status_code == 200
    assert susp_resp.json()["account_status"] == "SUSPENDED"

    act_resp = client.patch(
        f"/api/v1/admin/merchants/{created['id']}/activate",
        headers=headers_a,
    )
    assert act_resp.status_code == 200
    assert act_resp.json()["account_status"] == "ACTIVE"


def test_ration_shop_crud_and_unique_shop_code(
    client: TestClient,
    two_admins: dict[str, object],
) -> None:
    """Verify shop creation, retrieval, filtering, updates, and case-insensitive unique shop codes."""
    admin_a: Admin = two_admins["admin_a"]  # type: ignore[assignment]
    headers_a: dict[str, str] = two_admins["headers_a"]  # type: ignore[assignment]

    shop1 = _create_shop(client, headers_a, shop_code=" fps_001 ")
    assert shop1["admin_id"] == admin_a.id
    assert shop1["shop_code"] == "FPS_001"

    shop2 = _create_shop(
        client,
        headers_a,
        shop_name="FPS Warangal",
        shop_code="FPS_002",
        district="Warangal",
        pincode="506001",
    )

    # Duplicate shop code (different case) rejected with 409
    dup_resp = client.post(
        "/api/v1/admin/shops",
        headers=headers_a,
        json={
            "shop_name": "Duplicate Code Shop",
            "shop_code": "fps_001",
            "address": "99 Market Road",
            "district": "Hyderabad",
            "state": "Telangana",
            "pincode": "500001",
            "contact_number": "9876543210",
        },
    )
    assert dup_resp.status_code == 409

    # List with filters
    list_resp = client.get(
        "/api/v1/admin/shops",
        headers=headers_a,
        params={"district": "warangal"},
    )
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1
    assert list_resp.json()["items"][0]["id"] == shop2["id"]

    # Retrieve & update
    assert client.get(f"/api/v1/admin/shops/{shop1['id']}", headers=headers_a).status_code == 200
    upd_resp = client.patch(
        f"/api/v1/admin/shops/{shop1['id']}",
        headers=headers_a,
        json={"shop_name": "FPS Ward 10 Central"},
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["shop_name"] == "FPS Ward 10 Central"

    # Updating shop_code to an existing code returns 409
    conflict_upd = client.patch(
        f"/api/v1/admin/shops/{shop2['id']}",
        headers=headers_a,
        json={"shop_code": "FPS_001"},
    )
    assert conflict_upd.status_code == 409


def test_assignments_constraints_deactivation_and_merchant_status_independence(
    client: TestClient,
    two_admins: dict[str, object],
) -> None:
    """Verify assignment rules, duplicate active guard, deactivation, and independent status."""
    headers_a: dict[str, str] = two_admins["headers_a"]  # type: ignore[assignment]

    merchant = _create_merchant(client, headers_a, email="assign.m1@ration.local")
    merchant2 = _create_merchant(client, headers_a, email="assign.m2@ration.local")
    shop = _create_shop(client, headers_a, shop_code="FPS_A1")
    shop2 = _create_shop(client, headers_a, shop_code="FPS_A2")

    # Assign merchant to shop1 and shop2 (multi-shop assignment allowed)
    a1 = client.post(
        "/api/v1/admin/assignments",
        headers=headers_a,
        json={"merchant_id": merchant["id"], "shop_id": shop["id"]},
    )
    assert a1.status_code == 201
    a1_body = a1.json()
    assert a1_body["assignment_status"] == "ACTIVE"
    assert a1_body["shop_code"] == "FPS_A1"
    assert a1_body["merchant_email"] == "assign.m1@ration.local"

    assert (
        client.post(
            "/api/v1/admin/assignments",
            headers=headers_a,
            json={"merchant_id": merchant["id"], "shop_id": shop2["id"]},
        ).status_code
        == 201
    )

    # Duplicate active (merchant, shop) assignment rejected with 409
    dup_assign = client.post(
        "/api/v1/admin/assignments",
        headers=headers_a,
        json={"merchant_id": merchant["id"], "shop_id": shop["id"]},
    )
    assert dup_assign.status_code == 409

    # Deactivating merchant leaves existing assignment ACTIVE
    assert (
        client.patch(
            f"/api/v1/admin/merchants/{merchant['id']}/deactivate",
            headers=headers_a,
        ).status_code
        == 200
    )
    check_a1 = client.get(
        f"/api/v1/admin/assignments/{a1_body['id']}",
        headers=headers_a,
    )
    assert check_a1.status_code == 200
    assert check_a1.json()["assignment_status"] == "ACTIVE"

    # Cannot create a NEW assignment for an inactive or suspended merchant
    assert (
        client.post(
            "/api/v1/admin/assignments",
            headers=headers_a,
            json={"merchant_id": merchant["id"], "shop_id": shop["id"]},
        ).status_code
        == 400
    )
    assert (
        client.patch(
            f"/api/v1/admin/merchants/{merchant2['id']}/suspend",
            headers=headers_a,
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/v1/admin/assignments",
            headers=headers_a,
            json={"merchant_id": merchant2["id"], "shop_id": shop["id"]},
        ).status_code
        == 400
    )

    # Reactivate merchant, deactivate assignment, then re-assign cleanly
    assert (
        client.patch(
            f"/api/v1/admin/merchants/{merchant['id']}/activate",
            headers=headers_a,
        ).status_code
        == 200
    )
    deact_a1 = client.patch(
        f"/api/v1/admin/assignments/{a1_body['id']}/deactivate",
        headers=headers_a,
    )
    assert deact_a1.status_code == 200
    assert deact_a1.json()["assignment_status"] == "INACTIVE"

    # Redundant deactivation returns 400
    assert (
        client.patch(
            f"/api/v1/admin/assignments/{a1_body['id']}/deactivate",
            headers=headers_a,
        ).status_code
        == 400
    )

    # Re-assigning the same pair after deactivation succeeds while preserving inactive history
    reassign = client.post(
        "/api/v1/admin/assignments",
        headers=headers_a,
        json={"merchant_id": merchant["id"], "shop_id": shop["id"]},
    )
    assert reassign.status_code == 201
    list_all = client.get(
        "/api/v1/admin/assignments",
        headers=headers_a,
        params={"merchant_id": merchant["id"], "shop_id": shop["id"]},
    )
    assert list_all.status_code == 200
    assert list_all.json()["total"] == 2


def test_admin_ownership_isolation_and_rbac_enforcement(
    client: TestClient,
    two_admins: dict[str, object],
) -> None:
    """Verify strict admin data isolation and rejection of unauthenticated or merchant callers."""
    headers_a: dict[str, str] = two_admins["headers_a"]  # type: ignore[assignment]
    headers_b: dict[str, str] = two_admins["headers_b"]  # type: ignore[assignment]

    merchant_a = _create_merchant(client, headers_a, email="owner.a@ration.local")
    merchant_b = _create_merchant(client, headers_b, email="owner.b@ration.local")
    shop_a = _create_shop(client, headers_a, shop_code="SHOP_A1")
    shop_b = _create_shop(client, headers_b, shop_code="SHOP_B1")

    assign_a = client.post(
        "/api/v1/admin/assignments",
        headers=headers_a,
        json={"merchant_id": merchant_a["id"], "shop_id": shop_a["id"]},
    ).json()

    # Admin B only sees their own merchants, shops, and assignments
    assert client.get("/api/v1/admin/merchants", headers=headers_b).json()["total"] == 1
    assert client.get("/api/v1/admin/shops", headers=headers_b).json()["total"] == 1
    assert client.get("/api/v1/admin/assignments", headers=headers_b).json()["total"] == 0

    # Admin B cannot read or mutate Admin A's merchant, shop, or assignment via URL IDs
    assert client.get(f"/api/v1/admin/merchants/{merchant_a['id']}", headers=headers_b).status_code == 404
    assert (
        client.patch(
            f"/api/v1/admin/merchants/{merchant_a['id']}",
            headers=headers_b,
            json={"full_name": "Tampered"},
        ).status_code
        == 404
    )
    assert (
        client.patch(
            f"/api/v1/admin/merchants/{merchant_a['id']}/deactivate",
            headers=headers_b,
        ).status_code
        == 404
    )

    assert client.get(f"/api/v1/admin/shops/{shop_a['id']}", headers=headers_b).status_code == 404
    assert (
        client.patch(
            f"/api/v1/admin/shops/{shop_a['id']}",
            headers=headers_b,
            json={"shop_name": "Tampered Shop"},
        ).status_code
        == 404
    )

    assert client.get(f"/api/v1/admin/assignments/{assign_a['id']}", headers=headers_b).status_code == 404
    assert (
        client.patch(
            f"/api/v1/admin/assignments/{assign_a['id']}/deactivate",
            headers=headers_b,
        ).status_code
        == 404
    )

    # Admin B cannot cross-assign Admin A's merchant or shop
    assert (
        client.post(
            "/api/v1/admin/assignments",
            headers=headers_b,
            json={"merchant_id": merchant_a["id"], "shop_id": shop_b["id"]},
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/v1/admin/assignments",
            headers=headers_b,
            json={"merchant_id": merchant_b["id"], "shop_id": shop_a["id"]},
        ).status_code
        == 404
    )

    # Merchant token (403) and unauthenticated callers (401) rejected on all Phase 4 routes
    merchant_token = client.post(
        "/api/v1/auth/merchant/login",
        json={"email": "owner.a@ration.local", "password": "MerchantPass#1"},
    ).json()["access_token"]
    merchant_headers = {"Authorization": f"Bearer {merchant_token}"}

    for method, url in (
        ("GET", "/api/v1/admin/merchants"),
        ("POST", "/api/v1/admin/merchants"),
        ("GET", "/api/v1/admin/shops"),
        ("POST", "/api/v1/admin/shops"),
        ("GET", "/api/v1/admin/assignments"),
        ("POST", "/api/v1/admin/assignments"),
    ):
        assert client.request(method, url).status_code == 401
        assert client.request(method, url, headers=merchant_headers).status_code == 403


def test_commit_or_handle_db_error_hides_internal_sql_details(db_session: Session) -> None:
    """Verify IntegrityError and SQLAlchemyError roll back cleanly without leaking SQL details."""
    from fastapi import HTTPException
    from sqlalchemy.exc import IntegrityError, SQLAlchemyError

    from app.services.common import commit_or_handle_db_error

    class _FakeSession:
        def __init__(self, exc: Exception) -> None:
            self.exc = exc
            self.rolled_back = False

        def commit(self) -> None:
            raise self.exc

        def rollback(self) -> None:
            self.rolled_back = True

    integrity_session = _FakeSession(
        IntegrityError("INSERT INTO merchants ...", {}, Exception("Duplicate entry 'secret@sql'"))
    )
    with pytest.raises(HTTPException) as exc_info:
        commit_or_handle_db_error(integrity_session, conflict_detail="Duplicate entry conflict.")  # type: ignore[arg-type]
    assert exc_info.value.status_code == 409
    assert exc_info.value.detail == "Duplicate entry conflict."
    assert integrity_session.rolled_back is True

    generic_session = _FakeSession(SQLAlchemyError("Internal MySQL connection string secret"))
    with pytest.raises(HTTPException) as db_exc_info:
        commit_or_handle_db_error(generic_session)  # type: ignore[arg-type]
    assert db_exc_info.value.status_code == 500
    assert "secret" not in str(db_exc_info.value.detail).lower()
    assert generic_session.rolled_back is True
