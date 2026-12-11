"""Automated tests for password security, JWT authentication, and RBAC."""

from collections.abc import Generator
from datetime import timedelta

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings
from app.core.security import (
    TokenValidationError,
    UserRole,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.admin import Admin
from app.models.merchant import AccountStatus, Merchant

# Isolated in-memory SQLite test database (never modifies real MySQL data)
TEST_DATABASE_URL = "sqlite:///:memory:"


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    """Provide an isolated clean database session per test function."""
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
def seeded_users(db_session: Session) -> dict[str, object]:
    """Insert test admin and merchants across ACTIVE, INACTIVE, and SUSPENDED states."""
    admin = Admin(
        full_name="Test Administrator",
        email="admin.test@ration.local",
        password_hash=hash_password("AdminPass#2026"),
    )
    db_session.add(admin)
    db_session.flush()

    active_merchant = Merchant(
        admin_id=admin.id,
        full_name="Active Merchant",
        email="merchant.active@ration.local",
        phone_number="9876543210",
        password_hash=hash_password("MerchantPass#1"),
        account_status=AccountStatus.ACTIVE,
    )
    inactive_merchant = Merchant(
        admin_id=admin.id,
        full_name="Inactive Merchant",
        email="merchant.inactive@ration.local",
        phone_number="9876543211",
        password_hash=hash_password("MerchantPass#2"),
        account_status=AccountStatus.INACTIVE,
    )
    suspended_merchant = Merchant(
        admin_id=admin.id,
        full_name="Suspended Merchant",
        email="merchant.suspended@ration.local",
        phone_number="9876543212",
        password_hash=hash_password("MerchantPass#3"),
        account_status=AccountStatus.SUSPENDED,
    )
    db_session.add_all([active_merchant, inactive_merchant, suspended_merchant])
    db_session.commit()

    return {
        "admin": admin,
        "active_merchant": active_merchant,
        "inactive_merchant": inactive_merchant,
        "suspended_merchant": suspended_merchant,
    }


def test_password_hashing_and_verification() -> None:
    """Verify secure password hashing, matching, and input constraints."""
    raw_password = "SecurePassword!99"
    hashed = hash_password(raw_password)

    assert hashed != raw_password
    assert hashed.startswith("$2")
    assert verify_password(raw_password, hashed) is True
    assert verify_password("WrongPassword!99", hashed) is False
    assert verify_password("", hashed) is False
    assert verify_password("x" * 73, hashed) is False
    assert verify_password(raw_password, "invalid-hash-format") is False

    with pytest.raises(ValueError):
        hash_password("short")

    with pytest.raises(ValueError):
        hash_password("a" * 73)


def test_successful_admin_login_and_jwt_claims(
    client: TestClient,
    seeded_users: dict[str, object],
) -> None:
    """Verify admin login returns a valid signed Bearer JWT with expected claims."""
    admin: Admin = seeded_users["admin"]  # type: ignore[assignment]
    response = client.post(
        "/api/v1/auth/admin/login",
        json={"email": "ADMIN.TEST@ration.local", "password": "AdminPass#2026"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["role"] == "ADMIN"
    assert body["expires_in"] > 0
    assert "password_hash" not in body

    decoded = decode_access_token(body["access_token"])
    assert decoded.user_id == admin.id
    assert decoded.role == UserRole.ADMIN


def test_successful_merchant_login_and_jwt_claims(
    client: TestClient,
    seeded_users: dict[str, object],
) -> None:
    """Verify active merchant login returns a valid signed Bearer JWT."""
    merchant: Merchant = seeded_users["active_merchant"]  # type: ignore[assignment]
    response = client.post(
        "/api/v1/auth/merchant/login",
        json={"email": merchant.email, "password": "MerchantPass#1"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["role"] == "MERCHANT"

    decoded = decode_access_token(body["access_token"])
    assert decoded.user_id == merchant.id
    assert decoded.role == UserRole.MERCHANT


def test_invalid_login_credentials_do_not_leak_account_existence(
    client: TestClient,
    seeded_users: dict[str, object],
) -> None:
    """Ensure wrong password and unknown email produce identical 401 errors."""
    admin_wrong_pw = client.post(
        "/api/v1/auth/admin/login",
        json={"email": "admin.test@ration.local", "password": "WrongPassword"},
    )
    admin_unknown_email = client.post(
        "/api/v1/auth/admin/login",
        json={"email": "nobody@ration.local", "password": "WrongPassword"},
    )
    assert admin_wrong_pw.status_code == 401
    assert admin_unknown_email.status_code == 401
    assert admin_wrong_pw.json()["detail"] == admin_unknown_email.json()["detail"]

    merchant_wrong_pw = client.post(
        "/api/v1/auth/merchant/login",
        json={"email": "merchant.active@ration.local", "password": "WrongPassword"},
    )
    merchant_unknown_email = client.post(
        "/api/v1/auth/merchant/login",
        json={"email": "unknown.merchant@ration.local", "password": "WrongPassword"},
    )
    assert merchant_wrong_pw.status_code == 401
    assert merchant_unknown_email.status_code == 401
    assert merchant_wrong_pw.json()["detail"] == merchant_unknown_email.json()["detail"]


def test_inactive_and_suspended_merchants_rejected(
    client: TestClient,
    seeded_users: dict[str, object],
) -> None:
    """Reject INACTIVE and SUSPENDED merchants with 403 after password check."""
    inactive_resp = client.post(
        "/api/v1/auth/merchant/login",
        json={"email": "merchant.inactive@ration.local", "password": "MerchantPass#2"},
    )
    assert inactive_resp.status_code == 403
    assert "inactive" in inactive_resp.json()["detail"].lower()

    suspended_resp = client.post(
        "/api/v1/auth/merchant/login",
        json={"email": "merchant.suspended@ration.local", "password": "MerchantPass#3"},
    )
    assert suspended_resp.status_code == 403
    assert "suspended" in suspended_resp.json()["detail"].lower()

    # Wrong password for inactive account must still return 401 rather than 403
    inactive_bad_pw = client.post(
        "/api/v1/auth/merchant/login",
        json={"email": "merchant.inactive@ration.local", "password": "WrongPassword"},
    )
    assert inactive_bad_pw.status_code == 401


def test_valid_jwt_authentication_me_endpoint(
    client: TestClient,
    seeded_users: dict[str, object],
) -> None:
    """Verify `/auth/me` returns safe user profile and role for authenticated callers."""
    admin_login = client.post(
        "/api/v1/auth/admin/login",
        json={"email": "admin.test@ration.local", "password": "AdminPass#2026"},
    )
    admin_token = admin_login.json()["access_token"]

    me_admin = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert me_admin.status_code == 200
    assert me_admin.json() == {
        "id": seeded_users["admin"].id,  # type: ignore[attr-defined]
        "full_name": "Test Administrator",
        "email": "admin.test@ration.local",
        "role": "ADMIN",
        "account_status": None,
    }
    assert "password_hash" not in me_admin.json()

    merchant_login = client.post(
        "/api/v1/auth/merchant/login",
        json={"email": "merchant.active@ration.local", "password": "MerchantPass#1"},
    )
    merchant_token = merchant_login.json()["access_token"]

    me_merchant = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {merchant_token}"},
    )
    assert me_merchant.status_code == 200
    assert me_merchant.json()["role"] == "MERCHANT"
    assert me_merchant.json()["account_status"] == "ACTIVE"
    assert "password_hash" not in me_merchant.json()


def test_invalid_and_expired_jwt_rejected(
    client: TestClient,
    seeded_users: dict[str, object],
) -> None:
    """Reject malformed, tampered-signature, wrong-type, and expired JWT tokens."""
    admin: Admin = seeded_users["admin"]  # type: ignore[assignment]
    settings = get_settings()

    # Malformed token
    malformed_resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer not-a-valid-jwt"},
    )
    assert malformed_resp.status_code == 401

    # Tampered signature using wrong secret
    wrong_secret_token = jwt.encode(
        {
            "sub": str(admin.id),
            "role": "ADMIN",
            "type": "access",
            "iat": 1700000000,
            "exp": 9999999999,
        },
        "completely-wrong-secret-key-for-test",
        algorithm=settings.JWT_ALGORITHM,
    )
    tampered_resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {wrong_secret_token}"},
    )
    assert tampered_resp.status_code == 401

    # Expired token
    expired_token, _ = create_access_token(
        user_id=admin.id,
        role=UserRole.ADMIN,
        expires_delta=timedelta(seconds=-10),
    )
    expired_resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert expired_resp.status_code == 401

    with pytest.raises(TokenValidationError):
        decode_access_token(expired_token)


def test_rbac_role_isolation_and_missing_token_rejection(
    client: TestClient,
    seeded_users: dict[str, object],
    db_session: Session,
) -> None:
    """Ensure strict ADMIN vs MERCHANT endpoint isolation and 401 on missing tokens."""
    # Missing tokens rejected across all protected endpoints
    for endpoint in ("/api/v1/auth/me", "/api/v1/auth/admin/test", "/api/v1/auth/merchant/test"):
        missing_resp = client.get(endpoint)
        assert missing_resp.status_code == 401

    admin_token = client.post(
        "/api/v1/auth/admin/login",
        json={"email": "admin.test@ration.local", "password": "AdminPass#2026"},
    ).json()["access_token"]

    merchant_token = client.post(
        "/api/v1/auth/merchant/login",
        json={"email": "merchant.active@ration.local", "password": "MerchantPass#1"},
    ).json()["access_token"]

    # Admin can access admin/test, rejected from merchant/test
    assert (
        client.get(
            "/api/v1/auth/admin/test",
            headers={"Authorization": f"Bearer {admin_token}"},
        ).status_code
        == 200
    )
    assert (
        client.get(
            "/api/v1/auth/merchant/test",
            headers={"Authorization": f"Bearer {admin_token}"},
        ).status_code
        == 403
    )

    # Active merchant can access merchant/test, rejected from admin/test
    assert (
        client.get(
            "/api/v1/auth/merchant/test",
            headers={"Authorization": f"Bearer {merchant_token}"},
        ).status_code
        == 200
    )
    assert (
        client.get(
            "/api/v1/auth/admin/test",
            headers={"Authorization": f"Bearer {merchant_token}"},
        ).status_code
        == 403
    )

    # Suspending merchant invalidates subsequent requests even with an existing token
    merchant: Merchant = seeded_users["active_merchant"]  # type: ignore[assignment]
    merchant.account_status = AccountStatus.SUSPENDED
    db_session.commit()

    revoked_resp = client.get(
        "/api/v1/auth/merchant/test",
        headers={"Authorization": f"Bearer {merchant_token}"},
    )
    assert revoked_resp.status_code == 403


def test_admin_change_password_success(
    client: TestClient,
    seeded_users: dict[str, object],
    db_session: Session,
) -> None:
    """Verify authenticated admin can change password and subsequent login uses the new password."""
    admin: Admin = seeded_users["admin"]  # type: ignore[assignment]
    old_hash = admin.password_hash

    admin_token = client.post(
        "/api/v1/auth/admin/login",
        json={"email": "admin.test@ration.local", "password": "AdminPass#2026"},
    ).json()["access_token"]

    response = client.post(
        "/api/v1/auth/admin/change-password",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "current_password": "AdminPass#2026",
            "new_password": "NewAdminPass#2027",
            "confirm_password": "NewAdminPass#2027",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert "message" in body
    assert "password_hash" not in body
    assert "NewAdminPass#2027" not in body["message"]

    db_session.refresh(admin)
    assert admin.password_hash != old_hash
    assert admin.password_hash != "NewAdminPass#2027"
    assert verify_password("NewAdminPass#2027", admin.password_hash) is True

    # Old password fails, new password succeeds
    old_login = client.post(
        "/api/v1/auth/admin/login",
        json={"email": "admin.test@ration.local", "password": "AdminPass#2026"},
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/api/v1/auth/admin/login",
        json={"email": "admin.test@ration.local", "password": "NewAdminPass#2027"},
    )
    assert new_login.status_code == 200


def test_admin_change_password_incorrect_current_or_same_password(
    client: TestClient,
    seeded_users: dict[str, object],
    db_session: Session,
) -> None:
    """Reject incorrect current password and reusing the same password."""
    admin: Admin = seeded_users["admin"]  # type: ignore[assignment]
    original_hash = admin.password_hash

    admin_token = client.post(
        "/api/v1/auth/admin/login",
        json={"email": "admin.test@ration.local", "password": "AdminPass#2026"},
    ).json()["access_token"]

    wrong_current = client.post(
        "/api/v1/auth/admin/change-password",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "current_password": "WrongCurrentPassword",
            "new_password": "NewAdminPass#2027",
            "confirm_password": "NewAdminPass#2027",
        },
    )
    assert wrong_current.status_code == 400

    same_password = client.post(
        "/api/v1/auth/admin/change-password",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "current_password": "AdminPass#2026",
            "new_password": "AdminPass#2026",
            "confirm_password": "AdminPass#2026",
        },
    )
    assert same_password.status_code == 400

    db_session.refresh(admin)
    assert admin.password_hash == original_hash


def test_admin_change_password_validation_errors(
    client: TestClient,
    seeded_users: dict[str, object],
    db_session: Session,
) -> None:
    """Reject mismatched confirmation and invalid new password lengths (min 8 chars, max 72 bytes)."""
    admin: Admin = seeded_users["admin"]  # type: ignore[assignment]
    original_hash = admin.password_hash

    admin_token = client.post(
        "/api/v1/auth/admin/login",
        json={"email": "admin.test@ration.local", "password": "AdminPass#2026"},
    ).json()["access_token"]

    # Mismatched confirmation
    mismatch = client.post(
        "/api/v1/auth/admin/change-password",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "current_password": "AdminPass#2026",
            "new_password": "NewAdminPass#2027",
            "confirm_password": "DifferentPass#2027",
        },
    )
    assert mismatch.status_code == 422

    # Too short (< 8 chars), whitespace-only, ASCII > 72 bytes, multi-byte UTF-8 > 72 bytes
    invalid_passwords = [
        "Short1!",
        "        ",
        "A" * 73,
        "é" * 37,  # 37 chars, 74 UTF-8 bytes
    ]
    for bad_pw in invalid_passwords:
        resp = client.post(
            "/api/v1/auth/admin/change-password",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "current_password": "AdminPass#2026",
                "new_password": bad_pw,
                "confirm_password": bad_pw,
            },
        )
        assert resp.status_code == 422

    db_session.refresh(admin)
    assert admin.password_hash == original_hash


def test_admin_change_password_unauthorized_access(
    client: TestClient,
    seeded_users: dict[str, object],
) -> None:
    """Reject unauthenticated callers, invalid/expired tokens, and merchant tokens."""
    payload = {
        "current_password": "AdminPass#2026",
        "new_password": "NewAdminPass#2027",
        "confirm_password": "NewAdminPass#2027",
    }

    # Missing Bearer token
    assert client.post("/api/v1/auth/admin/change-password", json=payload).status_code == 401

    # Invalid token
    assert (
        client.post(
            "/api/v1/auth/admin/change-password",
            headers={"Authorization": "Bearer malformed-token"},
            json=payload,
        ).status_code
        == 401
    )

    # Expired admin token
    admin: Admin = seeded_users["admin"]  # type: ignore[assignment]
    expired_token, _ = create_access_token(
        user_id=admin.id,
        role=UserRole.ADMIN,
        expires_delta=timedelta(seconds=-10),
    )
    assert (
        client.post(
            "/api/v1/auth/admin/change-password",
            headers={"Authorization": f"Bearer {expired_token}"},
            json=payload,
        ).status_code
        == 401
    )

    # Merchant token rejected with 403 Forbidden
    merchant_token = client.post(
        "/api/v1/auth/merchant/login",
        json={"email": "merchant.active@ration.local", "password": "MerchantPass#1"},
    ).json()["access_token"]
    assert (
        client.post(
            "/api/v1/auth/admin/change-password",
            headers={"Authorization": f"Bearer {merchant_token}"},
            json=payload,
        ).status_code
        == 403
    )
