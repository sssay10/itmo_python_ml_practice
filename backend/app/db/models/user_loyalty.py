"""Current loyalty tier and discount cache per user (updated by monthly cron)."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.db.models.loyalty_tier import LoyaltyTier
    from app.db.models.user import User


class UserLoyaltyState(Base):
    """
    One row per user (PK = ``user_id``). ``activity_month_used`` is the first day of the calendar
    month whose successful prediction count was used for the last tier assignment.
    """

    __tablename__ = "user_loyalty_states"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    loyalty_tier_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("loyalty_tiers.id", ondelete="RESTRICT"), nullable=False
    )
    discount_percent_cached: Mapped[int] = mapped_column(Integer, nullable=False)
    activity_month_used: Mapped[date] = mapped_column(
        Date, nullable=False, comment="YYYY-MM-01 basis month for last recalculation."
    )
    effective_from: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    effective_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Optional exclusive end; null means current tier until next recalculation.",
    )

    user: Mapped[User] = relationship("User", back_populates="loyalty_state")
    tier: Mapped[LoyaltyTier] = relationship("LoyaltyTier", back_populates="user_loyalty_states")
