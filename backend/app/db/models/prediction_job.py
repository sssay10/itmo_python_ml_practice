"""Async prediction lifecycle + billing snapshot fields (variant B loyalty)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Integer, String, Text, UniqueConstraint, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.enum_column import enum_values
from app.db.enums import PredictionJobStatus

if TYPE_CHECKING:
    from app.db.models.transaction import Transaction
    from app.db.models.user import User


class PredictionJob(Base):
    """
    One row per prediction request. ``feature_payload`` mirrors the public API body;
    billing fields are filled when the job succeeds and credits are charged.
    """

    __tablename__ = "prediction_jobs"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="uq_prediction_jobs_user_idempotency_key",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    status: Mapped[PredictionJobStatus] = mapped_column(
        Enum(
            PredictionJobStatus,
            name="prediction_job_status",
            native_enum=True,
            values_callable=enum_values,
        ),
        nullable=False,
        default=PredictionJobStatus.QUEUED,
    )
    feature_payload: Mapped[dict] = mapped_column(JSONB, nullable=False)
    predicted_quality: Mapped[float | None] = mapped_column(Float, nullable=True)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    credits_charged: Mapped[int | None] = mapped_column(Integer, nullable=True)
    base_price_credits: Mapped[int | None] = mapped_column(Integer, nullable=True)
    discount_percent_applied: Mapped[int | None] = mapped_column(Integer, nullable=True)
    loyalty_tier_code_snapshot: Mapped[str | None] = mapped_column(String(32), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    user: Mapped[User] = relationship("User", back_populates="prediction_jobs")
    transactions: Mapped[list[Transaction]] = relationship(
        "Transaction", back_populates="prediction_job"
    )
