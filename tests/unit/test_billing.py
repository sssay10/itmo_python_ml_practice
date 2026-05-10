"""Unit tests for billing helpers."""

import pytest
from sqlalchemy.orm import Session
from unittest.mock import MagicMock

from app.core.config import settings
from app.db.models.billing_setting import BillingSetting
from app.services.billing import discounted_price_credits, get_prediction_base_price_credits


@pytest.mark.parametrize(
    ("base", "discount", "expected"),
    [
        (100, 0, 100),
        (100, 10, 90),
        (10, 15, 9),
        (100, 100, 0),
        (7, 50, 4),
        (3, -5, 3),
    ],
)
def test_discounted_price_credits(base: int, discount: int, expected: int) -> None:
    assert discounted_price_credits(base, discount) == expected


def test_get_prediction_base_price_from_db_row() -> None:
    session = MagicMock(spec=Session)
    session.get.return_value = BillingSetting(
        key="prediction_base_price_credits",
        value_int=42,
        description=None,
    )
    assert get_prediction_base_price_credits(session) == 42
    session.get.assert_called_once_with(BillingSetting, "prediction_base_price_credits")


def test_get_prediction_base_price_fallback_when_missing_row() -> None:
    session = MagicMock(spec=Session)
    session.get.return_value = None
    assert get_prediction_base_price_credits(session) == settings.prediction_base_price_credits


def test_get_prediction_base_price_fallback_when_value_none() -> None:
    session = MagicMock(spec=Session)
    row = BillingSetting(key="prediction_base_price_credits", value_int=None, description=None)
    session.get.return_value = row
    assert get_prediction_base_price_credits(session) == settings.prediction_base_price_credits
