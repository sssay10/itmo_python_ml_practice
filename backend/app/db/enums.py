"""Database-facing enumerations (stored as native ENUM in PostgreSQL)."""

from enum import StrEnum


class UserRole(StrEnum):
    USER = "user"
    ADMIN = "admin"


class PredictionJobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class TransactionType(StrEnum):
    """Ledger entry classification."""

    PREDICTION_CHARGE = "prediction_charge"
    TOPUP = "topup"
    REFUND = "refund"
    LOYALTY_ADJUSTMENT = "loyalty_adjustment"
    ADMIN_ADJUSTMENT = "admin_adjustment"
