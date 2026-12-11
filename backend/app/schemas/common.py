"""Shared Pydantic validation types and pagination response wrappers."""

from typing import Annotated, Generic, TypeVar

from pydantic import BaseModel, BeforeValidator, Field

T = TypeVar("T")


def _normalize_email(value: object) -> object:
    if isinstance(value, str):
        return value.strip().lower()
    return value


def _normalize_code(value: object) -> object:
    if isinstance(value, str):
        return value.strip().upper()
    return value


def _strip_text(value: object) -> object:
    if isinstance(value, str):
        return value.strip()
    return value


def _normalize_whitespace(value: object) -> object:
    if isinstance(value, str):
        return " ".join(value.split())
    return value


EmailField = Annotated[
    str,
    BeforeValidator(_normalize_email),
    Field(
        min_length=5,
        max_length=255,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
        description="Valid email address",
    ),
]

PhoneField = Annotated[
    str,
    BeforeValidator(_strip_text),
    Field(
        min_length=10,
        max_length=20,
        pattern=r"^\+?[0-9][0-9\-\s]{8,18}[0-9]$",
        description="Valid contact phone number",
    ),
]

PincodeField = Annotated[
    str,
    BeforeValidator(_strip_text),
    Field(
        min_length=6,
        max_length=10,
        pattern=r"^\d{6}$",
        description="6-digit postal PIN code",
    ),
]

ShopCodeField = Annotated[
    str,
    BeforeValidator(_normalize_code),
    Field(
        min_length=2,
        max_length=50,
        pattern=r"^[A-Z0-9_-]+$",
        description="Unique ration shop identifier code (letters, digits, underscores, hyphens)",
    ),
]

RationCardField = Annotated[
    str,
    BeforeValidator(_normalize_code),
    Field(
        min_length=4,
        max_length=50,
        pattern=r"^[A-Z0-9_-]+$",
        description="Unique ration card number (letters, digits, underscores, hyphens)",
    ),
]


class PaginatedResponse(BaseModel, Generic[T]):
    """Standard paginated collection response wrapper."""

    items: list[T]
    total: int
    skip: int
    limit: int
