"""Pydantic schemas for Merchant-Shop Assignment management endpoints."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.assignment import AssignmentStatus
from app.models.merchant import AccountStatus


class AssignmentCreate(BaseModel):
    """Payload for assigning an active merchant to a ration shop."""

    merchant_id: int = Field(gt=0)
    shop_id: int = Field(gt=0)


class AssignmentUpdate(BaseModel):
    """Payload for updating an assignment's status."""

    assignment_status: AssignmentStatus


class AssignmentRead(BaseModel):
    """Serialized assignment record returned by API responses."""

    id: int
    merchant_id: int
    shop_id: int
    assigned_at: datetime
    assignment_status: AssignmentStatus

    model_config = ConfigDict(from_attributes=True)


class AssignmentDetailRead(AssignmentRead):
    """Assignment record enriched with safe merchant and ration shop summaries."""

    merchant_name: str
    merchant_email: str
    merchant_status: AccountStatus
    shop_name: str
    shop_code: str
