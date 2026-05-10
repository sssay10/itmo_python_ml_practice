"""
ORM models for PostgreSQL.

Import this module (side effects) so ``Base.metadata`` contains every table before migrations
or ``create_all`` run.
"""

from app.db.base import Base
from app.db.models.billing_setting import BillingSetting
from app.db.models.loyalty_tier import LoyaltyTier
from app.db.models.prediction_job import PredictionJob
from app.db.models.transaction import Transaction
from app.db.models.user import User
from app.db.models.user_loyalty import UserLoyaltyState
from app.db.models.user_monthly_stats import UserMonthlyPredictionStats
from app.db.models.wallet import Wallet

__all__ = [
    "Base",
    "BillingSetting",
    "LoyaltyTier",
    "PredictionJob",
    "Transaction",
    "User",
    "UserLoyaltyState",
    "UserMonthlyPredictionStats",
    "Wallet",
]
