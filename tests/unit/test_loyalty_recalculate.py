"""Unit tests for monthly loyalty recalculation."""

import uuid
from types import SimpleNamespace
from unittest.mock import MagicMock

from sqlalchemy.orm import Session

from app.services.loyalty import recalculate_loyalty_for_all_users


def test_recalculate_creates_state_when_missing() -> None:
    closed = __import__("datetime").date(2026, 2, 1)
    uid = uuid.uuid4()

    user = MagicMock()
    user.id = uid

    stats = MagicMock(successful_prediction_count=10)

    tier_rows = [
        SimpleNamespace(min_successful_predictions_in_month=15, id=3, discount_percent=5, code="gold"),
        SimpleNamespace(min_successful_predictions_in_month=5, id=2, discount_percent=3, code="silver"),
        SimpleNamespace(min_successful_predictions_in_month=0, id=1, discount_percent=0, code="bronze"),
    ]

    session = MagicMock(spec=Session)
    q_users = MagicMock(all=MagicMock(return_value=[user]))
    q_stats = MagicMock(first=MagicMock(return_value=stats))
    q_tiers = MagicMock(all=MagicMock(return_value=tier_rows))
    session.scalars.side_effect = [q_users, q_stats, q_tiers]

    session.get.return_value = None

    n = recalculate_loyalty_for_all_users(session, closed_activity_month=closed)

    assert n == 1
    session.add.assert_called_once()


def test_recalculate_skips_when_no_tier_matches() -> None:
    session = MagicMock(spec=Session)
    user = MagicMock(id=uuid.uuid4())

    tier_rows = [
        SimpleNamespace(min_successful_predictions_in_month=100, id=9, discount_percent=0, code="impossible"),
    ]

    q_users = MagicMock(all=MagicMock(return_value=[user]))
    q_stats = MagicMock(first=MagicMock(return_value=None))
    q_tiers = MagicMock(all=MagicMock(return_value=tier_rows))
    session.scalars.side_effect = [q_users, q_stats, q_tiers]

    assert (
        recalculate_loyalty_for_all_users(
            session, closed_activity_month=__import__("datetime").date(2026, 1, 1)
        )
        == 0
    )


def test_recalculate_updates_existing_state() -> None:
    closed = __import__("datetime").date(2026, 3, 1)
    user = MagicMock(id=uuid.uuid4())
    stats = MagicMock(successful_prediction_count=20)
    tier_rows = [
        SimpleNamespace(min_successful_predictions_in_month=15, id=3, discount_percent=10, code="gold"),
        SimpleNamespace(min_successful_predictions_in_month=0, id=1, discount_percent=0, code="bronze"),
    ]
    existing = MagicMock()

    session = MagicMock(spec=Session)
    session.scalars.side_effect = [
        MagicMock(all=MagicMock(return_value=[user])),
        MagicMock(first=MagicMock(return_value=stats)),
        MagicMock(all=MagicMock(return_value=tier_rows)),
    ]
    session.get.return_value = existing

    assert recalculate_loyalty_for_all_users(session, closed_activity_month=closed) == 1
    assert existing.loyalty_tier_id == 3
    assert existing.discount_percent_cached == 10
    session.add.assert_not_called()
