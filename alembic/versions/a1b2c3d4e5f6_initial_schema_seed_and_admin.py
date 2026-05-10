"""Единственная стартовая миграция: схема, сиды лояльности/биллинга, админ.

Revision ID: a1b2c3d4e5f6
Revises:
Create Date: 2026-05-10

Сброс данных: удалите том Postgres и снова ``alembic upgrade head``.

Админ: ``wine-ml-admin@example.com`` / ``AdminDevChangeMe!``
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_ADMIN_ID = "11111111-1111-4111-8111-111111111111"
_ADMIN_EMAIL = "wine-ml-admin@example.com"
_ADMIN_HASH = "$2b$12$lm/FCwRSIUNvJVEuURFjvePOw8sbsGCBH6rtMKq1oBbwiJX719WJm"
_WELCOME_BALANCE = 1000


def upgrade() -> None:
    op.create_table(
        "billing_settings",
        sa.Column("key", sa.String(length=64), nullable=False),
        sa.Column("value_int", sa.Integer(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("key"),
    )
    op.create_table(
        "loyalty_tiers",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("display_name", sa.String(length=64), nullable=False),
        sa.Column("min_successful_predictions_in_month", sa.Integer(), nullable=False),
        sa.Column(
            "discount_percent",
            sa.Integer(),
            nullable=False,
            comment="0–100 discount on base prediction price.",
        ),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code", name="uq_loyalty_tiers_code"),
    )
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.Enum("user", "admin", name="user_role"), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)
    op.create_table(
        "prediction_jobs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column(
            "status",
            sa.Enum("queued", "running", "succeeded", "failed", name="prediction_job_status"),
            nullable=False,
        ),
        sa.Column("feature_payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("predicted_quality", sa.Float(), nullable=True),
        sa.Column("model_version", sa.String(length=64), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("credits_charged", sa.Integer(), nullable=True),
        sa.Column("base_price_credits", sa.Integer(), nullable=True),
        sa.Column("discount_percent_applied", sa.Integer(), nullable=True),
        sa.Column("loyalty_tier_code_snapshot", sa.String(length=32), nullable=True),
        sa.Column("idempotency_key", sa.String(length=128), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="uq_prediction_jobs_user_idempotency_key",
        ),
    )
    op.create_index(
        op.f("ix_prediction_jobs_user_id"),
        "prediction_jobs",
        ["user_id"],
        unique=False,
    )
    op.create_table(
        "user_loyalty_states",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("loyalty_tier_id", sa.Integer(), nullable=False),
        sa.Column("discount_percent_cached", sa.Integer(), nullable=False),
        sa.Column(
            "activity_month_used",
            sa.Date(),
            nullable=False,
            comment="YYYY-MM-01 basis month for last recalculation.",
        ),
        sa.Column(
            "effective_from",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "effective_until",
            sa.DateTime(timezone=True),
            nullable=True,
            comment="Optional exclusive end; null means current tier until next recalculation.",
        ),
        sa.ForeignKeyConstraint(["loyalty_tier_id"], ["loyalty_tiers.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id"),
    )
    op.create_table(
        "user_monthly_prediction_stats",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column(
            "activity_month",
            sa.Date(),
            nullable=False,
            comment="First day of calendar month (UTC or configured TZ).",
        ),
        sa.Column("successful_prediction_count", sa.Integer(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "activity_month", name="uq_user_monthly_stats_user_month"),
    )
    op.create_index(
        op.f("ix_user_monthly_prediction_stats_user_id"),
        "user_monthly_prediction_stats",
        ["user_id"],
        unique=False,
    )
    op.create_table(
        "wallets",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("balance_credits", sa.Integer(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id"),
    )
    op.create_table(
        "transactions",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column(
            "amount_credits",
            sa.Integer(),
            nullable=False,
            comment="Negative for debits, positive for credits/top-ups.",
        ),
        sa.Column(
            "type",
            sa.Enum(
                "prediction_charge",
                "topup",
                "refund",
                "loyalty_adjustment",
                "admin_adjustment",
                name="transaction_type",
            ),
            nullable=False,
        ),
        sa.Column("idempotency_key", sa.String(length=128), nullable=True),
        sa.Column("prediction_job_id", sa.Uuid(), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("extra", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["prediction_job_id"], ["prediction_jobs.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "idempotency_key", name="uq_transactions_user_idempotency_key"),
    )
    op.create_index(
        op.f("ix_transactions_prediction_job_id"),
        "transactions",
        ["prediction_job_id"],
        unique=False,
    )
    op.create_index(op.f("ix_transactions_user_id"), "transactions", ["user_id"], unique=False)

    bind = op.get_bind()
    bind.execute(
        sa.text(
            """
            INSERT INTO loyalty_tiers
                (code, display_name, min_successful_predictions_in_month, discount_percent, sort_order)
            VALUES
                ('bronze', 'Bronze', 0, 0, 0),
                ('silver', 'Silver', 5, 5, 1),
                ('gold', 'Gold', 15, 15, 2)
            ON CONFLICT ON CONSTRAINT uq_loyalty_tiers_code DO NOTHING
            """
        )
    )
    bind.execute(
        sa.text(
            """
            INSERT INTO billing_settings (key, value_int, description)
            VALUES (
                'prediction_base_price_credits',
                100,
                'Base credits charged per successful prediction (before loyalty discount)'
            )
            ON CONFLICT (key) DO NOTHING
            """
        )
    )
    bind.execute(
        sa.text(
            """
            INSERT INTO users (id, email, password_hash, role, is_active, created_at, updated_at)
            VALUES (
                CAST(:uid AS uuid),
                :email,
                :ph,
                'admin',
                true,
                now(),
                now()
            )
            ON CONFLICT (email) DO NOTHING
            """
        ),
        {"uid": _ADMIN_ID, "email": _ADMIN_EMAIL, "ph": _ADMIN_HASH},
    )
    bind.execute(
        sa.text(
            """
            INSERT INTO wallets (user_id, balance_credits, updated_at)
            SELECT CAST(:uid AS uuid), :bal, now()
            WHERE EXISTS (SELECT 1 FROM users WHERE id = CAST(:uid AS uuid))
            ON CONFLICT (user_id) DO NOTHING
            """
        ),
        {"uid": _ADMIN_ID, "bal": _WELCOME_BALANCE},
    )
    bind.execute(
        sa.text(
            """
            INSERT INTO user_loyalty_states (
                user_id,
                loyalty_tier_id,
                discount_percent_cached,
                activity_month_used,
                effective_from
            )
            SELECT
                CAST(:uid AS uuid),
                t.id,
                t.discount_percent,
                (date_trunc('month', timezone('UTC', now())))::date,
                now()
            FROM loyalty_tiers t
            WHERE t.code = 'bronze'
              AND EXISTS (SELECT 1 FROM users WHERE id = CAST(:uid AS uuid))
            ON CONFLICT (user_id) DO NOTHING
            """
        ),
        {"uid": _ADMIN_ID},
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_transactions_user_id"), table_name="transactions")
    op.drop_index(op.f("ix_transactions_prediction_job_id"), table_name="transactions")
    op.drop_table("transactions")
    op.drop_table("wallets")
    op.drop_index(
        op.f("ix_user_monthly_prediction_stats_user_id"),
        table_name="user_monthly_prediction_stats",
    )
    op.drop_table("user_monthly_prediction_stats")
    op.drop_table("user_loyalty_states")
    op.drop_index(op.f("ix_prediction_jobs_user_id"), table_name="prediction_jobs")
    op.drop_table("prediction_jobs")
    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_table("users")
    op.drop_table("loyalty_tiers")
    op.drop_table("billing_settings")
    sa.Enum(name="transaction_type").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="prediction_job_status").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="user_role").drop(op.get_bind(), checkfirst=True)
