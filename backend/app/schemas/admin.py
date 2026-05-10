"""Request/response models for admin API."""

from __future__ import annotations

import uuid
from datetime import date, datetime

from pydantic import BaseModel, Field, model_validator


class LoyaltyTierAdminResponse(BaseModel):
    id: int
    code: str
    display_name: str
    min_successful_predictions_in_month: int
    discount_percent: int
    sort_order: int


class LoyaltyTierPatchRequest(BaseModel):
    display_name: str | None = Field(default=None, max_length=64)
    min_successful_predictions_in_month: int | None = Field(default=None, ge=0)
    discount_percent: int | None = Field(default=None, ge=0, le=100)

    @model_validator(mode="after")
    def at_least_one_field(self) -> LoyaltyTierPatchRequest:
        if not any(
            [
                self.display_name is not None,
                self.min_successful_predictions_in_month is not None,
                self.discount_percent is not None,
            ]
        ):
            raise ValueError("At least one field must be set")
        return self


class LoyaltyRecalculateRequest(BaseModel):
    """Month whose prediction stats determine tier (typically previous month). Use YYYY-MM-01."""

    activity_month: date | None = None


class LoyaltyRecalculateResponse(BaseModel):
    activity_month: date
    users_updated: int


class UserBalanceAdminItem(BaseModel):
    id: uuid.UUID
    email: str
    role: str
    is_active: bool
    balance_credits: int
    loyalty_tier_code: str | None = None
    discount_percent_cached: int | None = None
    created_at: datetime


class BasePredictionPriceResponse(BaseModel):
    key: str
    value_int: int
    description: str | None = None


class BasePredictionPricePatchRequest(BaseModel):
    value_int: int = Field(..., ge=1, le=1_000_000)
