"""Loyalty tier resolution (variant B) from monthly successful prediction counts."""

import uuid
from datetime import UTC, date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.loyalty_tier import LoyaltyTier
from app.db.models.user import User
from app.db.models.user_loyalty import UserLoyaltyState
from app.db.models.user_monthly_stats import UserMonthlyPredictionStats


def activity_month_for_timestamp(ts: datetime | None = None) -> date:
    """First calendar day of the month (UTC) for loyalty counters."""
    now = ts or datetime.now(tz=UTC)
    return date(now.year, now.month, 1)


def previous_activity_month(ref: date | None = None) -> date:
    base = ref or activity_month_for_timestamp()
    if base.month == 1:
        return date(base.year - 1, 12, 1)
    return date(base.year, base.month - 1, 1)


def tier_for_success_count(session: Session, success_count: int) -> LoyaltyTier | None:
    tiers = session.scalars(
        select(LoyaltyTier).order_by(LoyaltyTier.min_successful_predictions_in_month.desc())
    ).all()
    for tier in tiers:
        if success_count >= tier.min_successful_predictions_in_month:
            return tier
    return None


def increment_monthly_success(session: Session, user_id: uuid.UUID, *, activity_month: date) -> None:
    row = session.scalars(
        select(UserMonthlyPredictionStats)
        .where(
            UserMonthlyPredictionStats.user_id == user_id,
            UserMonthlyPredictionStats.activity_month == activity_month,
        )
        .with_for_update()
    ).first()
    if row is None:
        session.add(
            UserMonthlyPredictionStats(
                user_id=user_id,
                activity_month=activity_month,
                successful_prediction_count=1,
            )
        )
    else:
        row.successful_prediction_count += 1


def recalculate_loyalty_for_all_users(session: Session, *, closed_activity_month: date) -> int:
    """
    Assign tiers from stats for ``closed_activity_month`` (typically previous calendar month).
    Returns number of users updated.
    """
    users = session.scalars(select(User)).all()
    updated = 0
    for user in users:
        stats = session.scalars(
            select(UserMonthlyPredictionStats).where(
                UserMonthlyPredictionStats.user_id == user.id,
                UserMonthlyPredictionStats.activity_month == closed_activity_month,
            )
        ).first()
        count = stats.successful_prediction_count if stats else 0
        tier = tier_for_success_count(session, count)
        if tier is None:
            continue
        state = session.get(UserLoyaltyState, user.id)
        if state is None:
            session.add(
                UserLoyaltyState(
                    user_id=user.id,
                    loyalty_tier_id=tier.id,
                    discount_percent_cached=tier.discount_percent,
                    activity_month_used=closed_activity_month,
                    effective_until=None,
                )
            )
        else:
            state.loyalty_tier_id = tier.id
            state.discount_percent_cached = tier.discount_percent
            state.activity_month_used = closed_activity_month
        updated += 1
    return updated
