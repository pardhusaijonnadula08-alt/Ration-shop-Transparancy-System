"""Authentication service handling admin and merchant credential verification."""

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import (
    UserRole,
    create_access_token,
    dummy_verify_password,
    hash_password,
    verify_password,
)
from app.models.admin import Admin
from app.models.merchant import AccountStatus, Merchant
from app.models.user import User
from app.schemas.auth import ChangePasswordResponse, TokenResponse, UserRegisterRequest
from app.services.common import commit_or_handle_db_error

_INVALID_CREDENTIALS_MSG = "Invalid email or password."


def _unauthorized_login() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=_INVALID_CREDENTIALS_MSG,
        headers={"WWW-Authenticate": "Bearer"},
    )


def authenticate_admin(db: Session, email: str, password: str) -> TokenResponse:
    """Verify administrator credentials and issue a signed JWT access token."""
    normalized_email = email.strip().lower()
    admin = db.scalar(select(Admin).where(Admin.email == normalized_email))

    if admin is None:
        dummy_verify_password(password)
        raise _unauthorized_login()

    if not verify_password(password, admin.password_hash):
        raise _unauthorized_login()

    access_token, expires_in = create_access_token(
        user_id=admin.id,
        role=UserRole.ADMIN,
    )
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=expires_in,
        role=UserRole.ADMIN,
    )


def authenticate_merchant(db: Session, email: str, password: str) -> TokenResponse:
    """Verify merchant credentials and active account status, then issue a JWT."""
    normalized_email = email.strip().lower()
    merchant = db.scalar(select(Merchant).where(Merchant.email == normalized_email))

    if merchant is None:
        dummy_verify_password(password)
        raise _unauthorized_login()

    if not verify_password(password, merchant.password_hash):
        raise _unauthorized_login()

    if merchant.account_status == AccountStatus.INACTIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Merchant account is inactive. Please contact an administrator.",
        )

    if merchant.account_status == AccountStatus.SUSPENDED:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Merchant account is suspended. Please contact an administrator.",
        )

    if merchant.account_status != AccountStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Merchant account is not permitted to sign in.",
        )

    access_token, expires_in = create_access_token(
        user_id=merchant.id,
        role=UserRole.MERCHANT,
    )
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=expires_in,
        role=UserRole.MERCHANT,
    )


def _change_account_password(
    db: Session,
    account: Admin | Merchant | User,
    current_password: str,
    new_password: str,
    success_message: str,
) -> ChangePasswordResponse:
    """Shared password-change flow verifying current password and hashing the new one."""
    if not verify_password(current_password, account.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )

    if verify_password(new_password, account.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be different from the current password.",
        )

    try:
        new_hash = hash_password(new_password)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc

    account.password_hash = new_hash
    db.add(account)
    db.commit()
    db.refresh(account)

    return ChangePasswordResponse(message=success_message)


def change_admin_password(
    db: Session,
    admin: Admin,
    current_password: str,
    new_password: str,
) -> ChangePasswordResponse:
    """Verify current credentials and update the administrator's password hash."""
    return _change_account_password(
        db=db,
        account=admin,
        current_password=current_password,
        new_password=new_password,
        success_message="Administrator password updated successfully.",
    )


def change_merchant_password(
    db: Session,
    merchant: Merchant,
    current_password: str,
    new_password: str,
) -> ChangePasswordResponse:
    """Verify current credentials and update the merchant's password hash."""
    return _change_account_password(
        db=db,
        account=merchant,
        current_password=current_password,
        new_password=new_password,
        success_message="Merchant password updated successfully.",
    )


def register_user(db: Session, payload: UserRegisterRequest) -> User:
    """Register a new public citizen/user account, always assigning USER role."""
    existing = db.scalar(select(User.id).where(User.email == payload.email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    user = User(
        full_name=payload.full_name,
        email=payload.email,
        phone_number=payload.phone_number,
        password_hash=hash_password(payload.password),
        is_active=True,
    )
    db.add(user)
    commit_or_handle_db_error(
        db,
        conflict_detail="An account with this email address already exists.",
    )
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> TokenResponse:
    """Verify public user credentials and issue a USER-role JWT access token."""
    normalized_email = email.strip().lower()
    user = db.scalar(select(User).where(User.email == normalized_email))

    if user is None:
        dummy_verify_password(password)
        raise _unauthorized_login()

    if not verify_password(password, user.password_hash):
        raise _unauthorized_login()

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive.",
        )

    access_token, expires_in = create_access_token(
        user_id=user.id,
        role=UserRole.USER,
    )
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=expires_in,
        role=UserRole.USER,
    )


def change_user_password(
    db: Session,
    user: User,
    current_password: str,
    new_password: str,
) -> ChangePasswordResponse:
    """Verify current credentials and update the user's password hash."""
    return _change_account_password(
        db=db,
        account=user,
        current_password=current_password,
        new_password=new_password,
        success_message="User password updated successfully.",
    )
