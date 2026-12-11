"""Authentication and RBAC verification endpoints."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import (
    AuthenticatedUser,
    get_current_admin,
    get_current_merchant,
    get_current_portal_user,
    get_current_user,
)
from app.core.security import UserRole
from app.db.session import get_db
from app.models.admin import Admin
from app.models.merchant import Merchant
from app.models.user import User
from app.schemas.auth import (
    AdminChangePasswordRequest,
    AuthenticatedUserResponse,
    ChangePasswordResponse,
    LoginRequest,
    LogoutResponse,
    RoleTestResponse,
    TokenResponse,
    UserRead,
    UserRegisterRequest,
)
from app.services.auth_service import (
    authenticate_admin,
    authenticate_merchant,
    authenticate_user,
    change_admin_password,
    register_user,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/admin/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Administrator login",
    responses={
        status.HTTP_200_OK: {"description": "Signed JWT access token issued"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Invalid email or password"},
    },
)
def admin_login(
    payload: LoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Authenticate an administrator using email and password and return a Bearer JWT."""
    return authenticate_admin(db=db, email=payload.email, password=payload.password)


@router.post(
    "/admin/change-password",
    response_model=ChangePasswordResponse,
    status_code=status.HTTP_200_OK,
    summary="Change authenticated administrator password",
    responses={
        status.HTTP_200_OK: {"description": "Administrator password updated successfully"},
        status.HTTP_400_BAD_REQUEST: {
            "description": "Current password is incorrect or new password matches current password"
        },
        status.HTTP_401_UNAUTHORIZED: {"description": "Missing, invalid, or expired Bearer token"},
        status.HTTP_403_FORBIDDEN: {"description": "Caller is not an administrator"},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": "Validation error (password length or confirmation mismatch)"
        },
    },
)
def admin_change_password(
    payload: AdminChangePasswordRequest,
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> ChangePasswordResponse:
    """Update the authenticated administrator's password after verifying the current password.

    Note: Access tokens are currently stateless JWTs; previously issued tokens
    remain valid until their configured expiration unless token-version tracking
    or server-side token revocation is introduced.
    """
    return change_admin_password(
        db=db,
        admin=current_admin,
        current_password=payload.current_password,
        new_password=payload.new_password,
    )


@router.post(
    "/merchant/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Merchant login",
    responses={
        status.HTTP_200_OK: {"description": "Signed JWT access token issued"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Invalid email or password"},
        status.HTTP_403_FORBIDDEN: {"description": "Merchant account is inactive or suspended"},
    },
)
def merchant_login(
    payload: LoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Authenticate an active merchant using email and password and return a Bearer JWT."""
    return authenticate_merchant(db=db, email=payload.email, password=payload.password)


@router.post(
    "/user/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Public user registration (assigns USER role automatically)",
    responses={
        status.HTTP_201_CREATED: {"description": "Citizen user account registered"},
        status.HTTP_409_CONFLICT: {"description": "Email address is already registered"},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": "Validation error (invalid email/phone, weak password, mismatched confirmation, or extra role fields)"
        },
    },
)
def user_register(
    payload: UserRegisterRequest,
    db: Session = Depends(get_db),
) -> UserRead:
    """Register a public citizen user account. Always enforces USER role."""
    user = register_user(db=db, payload=payload)
    return UserRead.model_validate(user)


@router.post(
    "/user/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Public user login",
    responses={
        status.HTTP_200_OK: {"description": "Signed JWT access token issued"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Invalid email or password"},
        status.HTTP_403_FORBIDDEN: {"description": "User account is inactive"},
    },
)
def user_login(
    payload: LoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Authenticate an active citizen user and return a USER-role Bearer JWT."""
    return authenticate_user(db=db, email=payload.email, password=payload.password)


@router.post(
    "/user/logout",
    response_model=LogoutResponse,
    status_code=status.HTTP_200_OK,
    summary="User logout",
    responses={
        status.HTTP_200_OK: {"description": "Session logout acknowledged"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Missing, invalid, or expired Bearer token"},
        status.HTTP_403_FORBIDDEN: {"description": "Caller is not a USER account"},
    },
)
def user_logout(
    _current_user: User = Depends(get_current_portal_user),
) -> LogoutResponse:
    """Acknowledge user sign-out; client clears the stateless Bearer token."""
    return LogoutResponse(
        message="Logged out successfully. Discard your client access token."
    )


@router.get(
    "/me",
    response_model=AuthenticatedUserResponse,
    status_code=status.HTTP_200_OK,
    summary="Get authenticated user profile",
    responses={
        status.HTTP_200_OK: {"description": "Basic profile and verified role of current user"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Missing, invalid, or expired Bearer token"},
        status.HTTP_403_FORBIDDEN: {"description": "Merchant account is no longer active"},
    },
)
def read_current_user_profile(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> AuthenticatedUserResponse:
    """Return the currently authenticated user's basic profile and role."""
    return AuthenticatedUserResponse(
        id=current_user.id,
        full_name=current_user.full_name,
        email=current_user.email,
        role=current_user.role,
        account_status=current_user.account_status,
    )


@router.get(
    "/admin/test",
    response_model=RoleTestResponse,
    status_code=status.HTTP_200_OK,
    summary="Verify administrator RBAC access",
    responses={
        status.HTTP_200_OK: {"description": "Caller is verified as ADMIN"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Missing, invalid, or expired Bearer token"},
        status.HTTP_403_FORBIDDEN: {"description": "Caller is not an administrator"},
    },
)
def test_admin_access(
    current_admin: Admin = Depends(get_current_admin),
) -> RoleTestResponse:
    """Temporary protected endpoint verifying administrator-only access."""
    return RoleTestResponse(
        message="Administrator access verified.",
        user_id=current_admin.id,
        email=current_admin.email,
        role=UserRole.ADMIN,
    )


@router.get(
    "/merchant/test",
    response_model=RoleTestResponse,
    status_code=status.HTTP_200_OK,
    summary="Verify merchant RBAC access",
    responses={
        status.HTTP_200_OK: {"description": "Caller is verified as an active MERCHANT"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Missing, invalid, or expired Bearer token"},
        status.HTTP_403_FORBIDDEN: {"description": "Caller is not an active merchant"},
    },
)
def test_merchant_access(
    current_merchant: Merchant = Depends(get_current_merchant),
) -> RoleTestResponse:
    """Temporary protected endpoint verifying merchant-only access."""
    return RoleTestResponse(
        message="Merchant access verified.",
        user_id=current_merchant.id,
        email=current_merchant.email,
        role=UserRole.MERCHANT,
    )


@router.get(
    "/user/test",
    response_model=RoleTestResponse,
    status_code=status.HTTP_200_OK,
    summary="Verify USER RBAC access",
    responses={
        status.HTTP_200_OK: {"description": "Caller is verified as an active USER"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Missing, invalid, or expired Bearer token"},
        status.HTTP_403_FORBIDDEN: {"description": "Caller is not an active USER"},
    },
)
def test_user_access(
    current_portal_user: User = Depends(get_current_portal_user),
) -> RoleTestResponse:
    """Protected endpoint verifying USER-only access."""
    return RoleTestResponse(
        message="User access verified.",
        user_id=current_portal_user.id,
        email=current_portal_user.email,
        role=UserRole.USER,
    )
