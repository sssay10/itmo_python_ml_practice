"""Reference tiers for variant B: thresholds on monthly successes + per-tier discount."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.db.models.user_loyalty import UserLoyaltyState


class LoyaltyTier(Base):
    """
    At monthly recalculation, assign the **highest** tier whose ``min_successful_predictions_in_month``
    is less than or equal to the user's successful prediction count in the closed activity month.
    """

    __tablename__ = "loyalty_tiers"
    __table_args__ = (UniqueConstraint("code", name="uq_loyalty_tiers_code"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    display_name: Mapped[str] = mapped_column(String(64), nullable=False)
    min_successful_predictions_in_month: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    discount_percent: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="0–100 discount on base prediction price."
    )
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    user_loyalty_states: Mapped[list[UserLoyaltyState]] = relationship(
        "UserLoyaltyState", back_populates="tier"
    )
