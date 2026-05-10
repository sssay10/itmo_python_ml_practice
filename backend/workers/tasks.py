"""Celery tasks: prediction pipeline + monthly loyalty recalculation."""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime

from app.core.config import settings
from app.db.enums import PredictionJobStatus, TransactionType
from app.db.models.loyalty_tier import LoyaltyTier
from app.db.models.prediction_job import PredictionJob
from app.db.models.transaction import Transaction
from app.db.models.user_loyalty import UserLoyaltyState
from app.db.models.wallet import Wallet
from app.db.session import SessionLocal
from app.ml.predictor import predict_wine_quality
from app.services.billing import discounted_price_credits, get_prediction_base_price_credits
from app.services.loyalty import (
    activity_month_for_timestamp,
    increment_monthly_success,
    previous_activity_month,
    recalculate_loyalty_for_all_users,
)
from workers.celery_app import celery_app

log = logging.getLogger(__name__)


def _mark_failed(job_id: uuid.UUID, message: str) -> None:
    with SessionLocal() as db:
        with db.begin():
            job = db.get(PredictionJob, job_id, with_for_update=True)
            if job is None:
                return
            if job.status != PredictionJobStatus.QUEUED:
                return
            job.status = PredictionJobStatus.FAILED
            job.error_message = message
            job.completed_at = datetime.now(tz=UTC)


@celery_app.task(name="workers.tasks.run_prediction_job")
def run_prediction_job(job_id: str) -> None:
    jid = uuid.UUID(job_id)
    db = SessionLocal()
    try:
        with db.begin():
            job = db.get(PredictionJob, jid, with_for_update=True)
            if job is None:
                log.warning("prediction job missing: %s", job_id)
                return
            if job.status != PredictionJobStatus.QUEUED:
                return

            job.started_at = datetime.now(tz=UTC)
            quality = predict_wine_quality(job.feature_payload)

            wallet = db.get(Wallet, job.user_id, with_for_update=True)
            if wallet is None:
                wallet = Wallet(user_id=job.user_id, balance_credits=0)
                db.add(wallet)
                db.flush()

            base = get_prediction_base_price_credits(db)
            discount = 0
            tier_code = None
            loyalty = db.get(UserLoyaltyState, job.user_id)
            if loyalty is not None:
                discount = loyalty.discount_percent_cached
                tier = db.get(LoyaltyTier, loyalty.loyalty_tier_id)
                if tier is not None:
                    tier_code = tier.code

            final_price = discounted_price_credits(base, discount)
            if wallet.balance_credits < final_price:
                job.status = PredictionJobStatus.FAILED
                job.error_message = "Insufficient credits"
                job.completed_at = datetime.now(tz=UTC)
                return

            wallet.balance_credits -= final_price
            job.status = PredictionJobStatus.SUCCEEDED
            job.predicted_quality = quality
            job.model_version = settings.model_version
            job.credits_charged = final_price
            job.base_price_credits = base
            job.discount_percent_applied = discount
            job.loyalty_tier_code_snapshot = tier_code
            job.completed_at = datetime.now(tz=UTC)
            job.error_message = None

            db.add(
                Transaction(
                    user_id=job.user_id,
                    amount_credits=-final_price,
                    type=TransactionType.PREDICTION_CHARGE,
                    prediction_job_id=job.id,
                    extra={"model_version": settings.model_version},
                )
            )
            increment_monthly_success(
                db,
                job.user_id,
                activity_month=activity_month_for_timestamp(),
            )
    except Exception as exc:
        log.exception("prediction job error: %s", job_id)
        _mark_failed(jid, str(exc))
    finally:
        db.close()


@celery_app.task(name="workers.tasks.recalculate_loyalty_monthly")
def recalculate_loyalty_monthly() -> int:
    closed_month = previous_activity_month()
    with SessionLocal() as db:
        updated = recalculate_loyalty_for_all_users(db, closed_activity_month=closed_month)
        db.commit()
        log.info("loyalty recalculation for %s updated=%s users", closed_month, updated)
        return updated
