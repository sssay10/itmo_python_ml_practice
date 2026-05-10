"""Prediction job API schemas."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.db.enums import PredictionJobStatus


class PredictionJobCreateResponse(BaseModel):
    job_id: uuid.UUID
    status: PredictionJobStatus


class PredictionJobStatusResponse(BaseModel):
    job_id: uuid.UUID
    status: PredictionJobStatus
    predicted_quality: float | None = None
    model_version: str | None = None
    error_message: str | None = None
    credits_charged: int | None = None
    base_price_credits: int | None = None
    discount_percent_applied: int | None = None
    loyalty_tier_code_snapshot: str | None = None
    created_at: datetime
    completed_at: datetime | None = None


class TopUpRequest(BaseModel):
    amount_credits: int = Field(..., gt=0, le=1_000_000)
    reference: str | None = Field(None, max_length=128, description="Stub payment reference")


class TopUpResponse(BaseModel):
    new_balance: int
    transaction_id: int


class TransactionItem(BaseModel):
    id: int
    amount_credits: int
    type: str
    created_at: datetime
    prediction_job_id: uuid.UUID | None = None

    model_config = {"from_attributes": True}
