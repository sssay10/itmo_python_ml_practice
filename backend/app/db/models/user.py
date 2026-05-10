"""Registered accounts (JWT subject will map to ``users.id``)."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Enum, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.db.enum_column import enum_values
from app.db.enums import UserRole
from app.db.models.wallet import Wallet

if TYPE_CHECKING:
    from app.db.models.prediction_job import PredictionJob
    from app.db.models.transaction import Transaction
    from app.db.models.user_loyalty import UserLoyaltyState
    from app.db.models.user_monthly_stats import UserMonthlyPredictionStats


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        Enum(
            UserRole,
            name="user_role",
            native_enum=True,
            values_callable=enum_values,
        ),
        nullable=False,
        default=UserRole.USER,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    wallet: Mapped[Wallet] = relationship(back_populates="user", uselist=False)
    prediction_jobs: Mapped[list[PredictionJob]] = relationship(
        "PredictionJob", back_populates="user"
    )
    transactions: Mapped[list[Transaction]] = relationship(
        "Transaction", back_populates="user"
    )
    loyalty_state: Mapped[UserLoyaltyState | None] = relationship(
        "UserLoyaltyState", back_populates="user", uselist=False
    )
    monthly_stats: Mapped[list[UserMonthlyPredictionStats]] = relationship(
        "UserMonthlyPredictionStats", back_populates="user"
    )
