"""Reusable FastAPI authentication and Role-Based Access Control dependencies."""

from collections.abc import Callable
from dataclasses import dataclass

from fastapi import Depends, HTTPException, Path, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import TokenValidationError, UserRole, decode_access_token
from app.db.session import get_db
from app.models.admin import Admin
from app.models.assignment import AssignmentStatus, MerchantShopAssignment
from app.models.merchant import AccountStatus, Merchant
from app.models.ration_shop import RationShop
from app.models.user import User

bearer_scheme = HTTPBearer(
    auto_error=False,
    description="Provide a valid JWT access token as `Bearer <token>`.",
)


@dataclass(frozen=True, slots=True)
class AuthenticatedUser:
    """Server-verified authenticated user context (excludes sensitive credentials)."""

    id: int
    full_name: str
    email: str
    role: UserRole
    account_status: AccountStatus | None = None


def _unauthorized_error(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> AuthenticatedUser:
    """Validate Bearer JWT token and load the corresponding server-side user record."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized_error("Authentication credentials were not provided.")

    try:
        token_payload = decode_access_token(credentials.credentials)
    except TokenValidationError as exc:
        raise _unauthorized_error(str(exc)) from exc

    if token_payload.role == UserRole.ADMIN:
        admin = db.get(Admin, token_payload.user_id)
        if admin is None:
            raise _unauthorized_error("Authenticated administrator account no longer exists.")
        return AuthenticatedUser(
            id=admin.id,
            full_name=admin.full_name,
            email=admin.email,
            role=UserRole.ADMIN,
        )

    if token_payload.role == UserRole.MERCHANT:
        merchant = db.get(Merchant, token_payload.user_id)
        if merchant is None:
            raise _unauthorized_error("Authenticated merchant account no longer exists.")
        if merchant.account_status != AccountStatus.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Merchant account is {merchant.account_status.value.lower()}.",
            )
        return AuthenticatedUser(
            id=merchant.id,
            full_name=merchant.full_name,
            email=merchant.email,
            role=UserRole.MERCHANT,
            account_status=merchant.account_status,
        )

    if token_payload.role == UserRole.USER:
        portal_user = db.get(User, token_payload.user_id)
        if portal_user is None:
            raise _unauthorized_error("Authenticated user account no longer exists.")
        if not portal_user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive.",
            )
        return AuthenticatedUser(
            id=portal_user.id,
            full_name=portal_user.full_name,
            email=portal_user.email,
            role=UserRole.USER,
            account_status=AccountStatus.ACTIVE,
        )

    raise _unauthorized_error("Unsupported user role.")


def require_roles(*allowed_roles: UserRole) -> Callable[[AuthenticatedUser], AuthenticatedUser]:
    """Dependency factory that restricts an endpoint to specific verified roles."""

    def role_guard(
        current_user: AuthenticatedUser = Depends(get_current_user),
    ) -> AuthenticatedUser:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource.",
            )
        return current_user

    return role_guard


def get_current_admin(
    current_user: AuthenticatedUser = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> Admin:
    """Ensure the authenticated caller is an administrator and return their ORM record."""
    admin = db.get(Admin, current_user.id)
    if admin is None:
        raise _unauthorized_error("Authenticated administrator account no longer exists.")
    return admin


def get_current_merchant(
    current_user: AuthenticatedUser = Depends(require_roles(UserRole.MERCHANT)),
    db: Session = Depends(get_db),
) -> Merchant:
    """Ensure the authenticated caller is an active merchant and return their ORM record."""
    merchant = db.get(Merchant, current_user.id)
    if merchant is None:
        raise _unauthorized_error("Authenticated merchant account no longer exists.")
    if merchant.account_status != AccountStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Merchant account is {merchant.account_status.value.lower()}.",
        )
    return merchant


def get_merchant_assigned_shop(
    shop_id: int = Path(gt=0),
    current_merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
) -> RationShop:
    """Verify the active merchant has an ACTIVE assignment to `shop_id` and return the shop."""
    shop = db.scalar(
        select(RationShop)
        .join(MerchantShopAssignment, MerchantShopAssignment.shop_id == RationShop.id)
        .where(
            RationShop.id == shop_id,
            MerchantShopAssignment.merchant_id == current_merchant.id,
            MerchantShopAssignment.assignment_status == AssignmentStatus.ACTIVE,
        )
    )
    if shop is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: you do not have an active assignment to this ration shop.",
        )
    return shop


def get_current_portal_user(
    current_user: AuthenticatedUser = Depends(require_roles(UserRole.USER)),
    db: Session = Depends(get_db),
) -> User:
    """Ensure the authenticated caller has the USER role and return their active ORM record."""
    portal_user = db.get(User, current_user.id)
    if portal_user is None:
        raise _unauthorized_error("Authenticated user account no longer exists.")
    if not portal_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive.",
        )
    return portal_user
