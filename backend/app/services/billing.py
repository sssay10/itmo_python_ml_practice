"""Billing helpers: base price from DB settings and discounted charge amount."""

import math

from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models.billing_setting import BillingSetting


def get_prediction_base_price_credits(session: Session) -> int:
    row = session.get(BillingSetting, "prediction_base_price_credits")
    if row is not None and row.value_int is not None:
        return row.value_int
    return settings.prediction_base_price_credits


def discounted_price_credits(base_credits: int, discount_percent: int) -> int:
    """Ceil of base * (1 - discount/100), floored at 0."""
    if discount_percent <= 0:
        return base_credits
    if discount_percent >= 100:
        return 0
    return max(
        0,
        math.ceil(base_credits * (100 - discount_percent) / 100),
    )
