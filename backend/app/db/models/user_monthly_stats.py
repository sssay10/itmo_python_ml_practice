"""Materialized successful prediction counts per user and calendar month (loyalty + analytics)."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, Date, DateTime, ForeignKey, Integer, UniqueConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.db.models.user import User


class UserMonthlyPredictionStats(Base):
    __tablename__ = "user_monthly_prediction_stats"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "activity_month",
            name="uq_user_monthly_stats_user_month",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    activity_month: Mapped[date] = mapped_column(
        Date, nullable=False, comment="First day of calendar month (UTC or configured TZ)."
    )
    successful_prediction_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    user: Mapped[User] = relationship("User", back_populates="monthly_stats")
