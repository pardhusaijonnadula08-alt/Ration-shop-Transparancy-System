"""Pydantic schemas for authentication, JWT responses, and RBAC verification."""

from datetime import datetime
from typing import Annotated

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from app.core.security import UserRole, validate_password_strength
from app.models.merchant import AccountStatus
from app.schemas.common import EmailField, PhoneField, _normalize_whitespace

UserFullNameField = Annotated[
    str,
    BeforeValidator(_normalize_whitespace),
    Field(min_length=2, max_length=120, description="User full name"),
]


class UserRegisterRequest(BaseModel):
    """Public self-registration payload for citizen/user accounts (always assigns USER role)."""

    model_config = ConfigDict(extra="forbid")

    full_name: UserFullNameField
    email: EmailField
    phone_number: PhoneField
    password: str = Field(
        min_length=1,
        max_length=256,
        description="Account password (minimum 8 characters, maximum 72 UTF-8 bytes)",
    )
    confirm_password: str = Field(
        min_length=1,
        max_length=256,
        description="Confirmation matching password",
    )

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        """Enforce password minimum length and bcrypt 72-byte maximum."""
        return validate_password_strength(value)

    @model_validator(mode="after")
    def validate_passwords_match(self) -> "UserRegisterRequest":
        """Ensure password and confirm_password match."""
        if self.password != self.confirm_password:
            raise ValueError("Password and confirm password do not match.")
        return self


class UserRead(BaseModel):
    """Serialized public portal user returned by API responses (excludes password hash)."""

    id: int
    full_name: str
    email: str
    phone_number: str
    role: UserRole = UserRole.USER
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LoginRequest(BaseModel):
    """Credentials payload for administrator and merchant login."""

    email: EmailField
    password: str = Field(
        min_length=1,
        max_length=256,
        description="Account password",
    )


class TokenResponse(BaseModel):
    """Bearer access token returned upon successful authentication."""

    access_token: str = Field(description="Signed JWT bearer access token")
    token_type: str = Field(default="bearer", description="HTTP authentication scheme")
    expires_in: int = Field(description="Token lifetime in seconds")
    role: UserRole = Field(description="Authenticated server-verified role")


class AuthenticatedUserResponse(BaseModel):
    """Safe authenticated user profile returned by `/auth/me`."""

    id: int
    full_name: str
    email: str
    role: UserRole
    account_status: AccountStatus | None = None


class RoleTestResponse(BaseModel):
    """Confirmation payload returned by temporary RBAC verification endpoints."""

    message: str
    user_id: int
    email: str
    role: UserRole


class ChangePasswordRequest(BaseModel):
    """Payload for an authenticated user to update their password."""

    current_password: str = Field(
        min_length=1,
        max_length=256,
        description="Current account password",
    )
    new_password: str = Field(
        min_length=1,
        max_length=256,
        description="New password (minimum 8 characters, maximum 72 UTF-8 bytes)",
    )
    confirm_password: str = Field(
        min_length=1,
        max_length=256,
        description="Confirmation matching new_password",
    )

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, value: str) -> str:
        """Enforce password minimum length and bcrypt 72-byte maximum."""
        return validate_password_strength(value)

    @model_validator(mode="after")
    def validate_passwords_match(self) -> "ChangePasswordRequest":
        """Ensure new_password and confirm_password match."""
        if self.new_password != self.confirm_password:
            raise ValueError("New password and password confirmation do not match.")
        return self


class AdminChangePasswordRequest(ChangePasswordRequest):
    """Backward-compatible alias for administrator password change requests."""


class MerchantChangePasswordRequest(ChangePasswordRequest):
    """Payload for an authenticated merchant to update their password."""


class UserChangePasswordRequest(ChangePasswordRequest):
    """Payload for an authenticated public user to update their password."""


class ChangePasswordResponse(BaseModel):
    """Safe confirmation payload returned after updating an account password."""

    message: str


class LogoutResponse(BaseModel):
    """Confirmation payload returned when a user explicitly signs out."""

    message: str
