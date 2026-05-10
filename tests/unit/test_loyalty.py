"""Unit tests for loyalty helpers."""

import uuid
from datetime import UTC, date, datetime
from unittest.mock import MagicMock

from sqlalchemy.orm import Session

from app.db.models.loyalty_tier import LoyaltyTier
from app.services import loyalty as loyalty_mod


def test_activity_month_for_timestamp_explicit() -> None:
    ts = datetime(2026, 3, 15, 12, 0, tzinfo=UTC)
    assert loyalty_mod.activity_month_for_timestamp(ts) == date(2026, 3, 1)


def test_previous_activity_month_january_wrap() -> None:
    ref = date(2026, 1, 1)
    assert loyalty_mod.previous_activity_month(ref) == date(2025, 12, 1)


def test_previous_activity_month_normal() -> None:
    ref = date(2026, 5, 1)
    assert loyalty_mod.previous_activity_month(ref) == date(2026, 4, 1)


def test_tier_for_success_count_selects_highest_qualifying() -> None:
    gold = MagicMock(spec=LoyaltyTier, min_successful_predictions_in_month=15, code="gold")
    silver = MagicMock(spec=LoyaltyTier, min_successful_predictions_in_month=5, code="silver")
    bronze = MagicMock(spec=LoyaltyTier, min_successful_predictions_in_month=0, code="bronze")
    ordered = [gold, silver, bronze]

    session = MagicMock(spec=Session)
    chain = session.scalars.return_value
    chain.all.return_value = ordered

    assert loyalty_mod.tier_for_success_count(session, 20) is gold
    assert loyalty_mod.tier_for_success_count(session, 10) is silver
    assert loyalty_mod.tier_for_success_count(session, 0) is bronze


def test_tier_for_success_count_none_when_below_all_thresholds() -> None:
    tier = MagicMock(spec=LoyaltyTier, min_successful_predictions_in_month=5, code="silver")
    session = MagicMock(spec=Session)
    session.scalars.return_value.all.return_value = [tier]

    assert loyalty_mod.tier_for_success_count(session, 0) is None


def test_increment_monthly_success_inserts_when_missing() -> None:
    session = MagicMock(spec=Session)
    session.scalars.return_value.first.return_value = None
    user_id = uuid.uuid4()

    loyalty_mod.increment_monthly_success(session, user_id, activity_month=date(2026, 2, 1))

    session.add.assert_called_once()
    added = session.add.call_args[0][0]
    assert added.user_id == user_id
    assert added.activity_month == date(2026, 2, 1)
    assert added.successful_prediction_count == 1


def test_increment_monthly_success_increments_existing() -> None:
    session = MagicMock(spec=Session)
    row = MagicMock(successful_prediction_count=3)
    session.scalars.return_value.first.return_value = row
    user_id = uuid.uuid4()

    loyalty_mod.increment_monthly_success(session, user_id, activity_month=date(2026, 2, 1))

    assert row.successful_prediction_count == 4
