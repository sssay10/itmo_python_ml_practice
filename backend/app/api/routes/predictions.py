"""Async wine-quality predictions (Celery worker performs inference + billing)."""

from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, status
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession
from app.core.config import settings
from app.metrics_business import prediction_jobs_enqueued_total, prediction_jobs_idempotent_hits_total
from app.db.enums import PredictionJobStatus
from app.db.models.prediction_job import PredictionJob
from app.schemas.predictions import PredictionJobCreateResponse, PredictionJobStatusResponse
from app.schemas.wine_quality import WineQualityPredictRequest

router = APIRouter(prefix="/predictions", tags=["predictions"])


@router.post(
    "",
    response_model=PredictionJobCreateResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def enqueue_prediction(
    payload: WineQualityPredictRequest,
    db: DbSession,
    user: CurrentUser,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> PredictionJobCreateResponse:
    if idempotency_key:
        existing = db.scalars(
            select(PredictionJob).where(
                PredictionJob.user_id == user.id,
                PredictionJob.idempotency_key == idempotency_key,
            )
        ).first()
        if existing is not None:
            prediction_jobs_idempotent_hits_total.inc()
            return PredictionJobCreateResponse(job_id=existing.id, status=existing.status)

    job = PredictionJob(
        user_id=user.id,
        status=PredictionJobStatus.QUEUED,
        feature_payload=payload.model_dump(),
        model_version=settings.model_version,
        idempotency_key=idempotency_key,
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    from workers.tasks import run_prediction_job

    run_prediction_job.delay(str(job.id))
    prediction_jobs_enqueued_total.inc()
    return PredictionJobCreateResponse(job_id=job.id, status=job.status)


@router.get("/{job_id}", response_model=PredictionJobStatusResponse)
def get_prediction_job(job_id: UUID, db: DbSession, user: CurrentUser) -> PredictionJobStatusResponse:
    job = db.get(PredictionJob, job_id)
    if job is None or job.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return PredictionJobStatusResponse(
        job_id=job.id,
        status=job.status,
        predicted_quality=job.predicted_quality,
        model_version=job.model_version,
        error_message=job.error_message,
        credits_charged=job.credits_charged,
        base_price_credits=job.base_price_credits,
        discount_percent_applied=job.discount_percent_applied,
        loyalty_tier_code_snapshot=job.loyalty_tier_code_snapshot,
        created_at=job.created_at,
        completed_at=job.completed_at,
    )
