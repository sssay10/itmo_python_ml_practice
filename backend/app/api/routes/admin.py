"""Admin-only API: loyalty configuration, manual recalculation, user balances."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Body
from sqlalchemy import select

from app.api.deps import AdminUser, DbSession
from app.core.config import settings as app_settings
from app.db.models.billing_setting import BillingSetting
from app.db.models.loyalty_tier import LoyaltyTier
from app.schemas.admin import (
    BasePredictionPricePatchRequest,
    BasePredictionPriceResponse,
    LoyaltyRecalculateRequest,
    LoyaltyRecalculateResponse,
    LoyaltyTierAdminResponse,
    LoyaltyTierPatchRequest,
    UserBalanceAdminItem,
)
from app.metrics_business import (
    admin_base_price_updates_total,
    admin_loyalty_recalc_total,
    admin_loyalty_tier_updates_total,
)
from app.services.billing import get_prediction_base_price_credits
from app.services.admin_service import (
    list_users_with_balances,
    update_loyalty_tier,
    user_to_balance_item,
)
from app.services.loyalty import previous_activity_month, recalculate_loyalty_for_all_users

router = APIRouter(prefix="/admin", tags=["admin"])

_BILLING_KEY = "prediction_base_price_credits"


def _normalize_month(d: date) -> date:
    return date(d.year, d.month, 1)


@router.get("/billing/base-prediction-price", response_model=BasePredictionPriceResponse)
def get_base_prediction_price(_admin: AdminUser, db: DbSession) -> BasePredictionPriceResponse:
    val = get_prediction_base_price_credits(db)
    row = db.get(BillingSetting, _BILLING_KEY)
    return BasePredictionPriceResponse(
        key=_BILLING_KEY,
        value_int=val,
        description=row.description if row else None,
    )


@router.patch("/billing/base-prediction-price", response_model=BasePredictionPriceResponse)
def patch_base_prediction_price(
    payload: BasePredictionPricePatchRequest,
    _admin: AdminUser,
    db: DbSession,
) -> BasePredictionPriceResponse:
    row = db.get(BillingSetting, _BILLING_KEY)
    if row is None:
        row = BillingSetting(
            key=_BILLING_KEY,
            value_int=payload.value_int,
            description="Base credits charged per successful prediction (before loyalty discount)",
        )
        db.add(row)
    else:
        row.value_int = payload.value_int
    db.commit()
    db.refresh(row)
    admin_base_price_updates_total.inc()
    return BasePredictionPriceResponse(
        key=row.key,
        value_int=row.value_int if row.value_int is not None else app_settings.prediction_base_price_credits,
        description=row.description,
    )


@router.get("/loyalty-tiers", response_model=list[LoyaltyTierAdminResponse])
def list_loyalty_tiers(_admin: AdminUser, db: DbSession) -> list[LoyaltyTier]:
    return list(
        db.scalars(
            select(LoyaltyTier).order_by(LoyaltyTier.sort_order.asc(), LoyaltyTier.id.asc())
        ).all()
    )


@router.patch("/loyalty-tiers/{tier_id}", response_model=LoyaltyTierAdminResponse)
def patch_loyalty_tier(
    tier_id: int,
    payload: LoyaltyTierPatchRequest,
    _admin: AdminUser,
    db: DbSession,
) -> LoyaltyTier:
    out = update_loyalty_tier(
        db,
        tier_id,
        display_name=payload.display_name,
        min_successful_predictions_in_month=payload.min_successful_predictions_in_month,
        discount_percent=payload.discount_percent,
    )
    admin_loyalty_tier_updates_total.inc()
    return out


@router.post("/loyalty/recalculate", response_model=LoyaltyRecalculateResponse)
def recalculate_loyalty(
    _admin: AdminUser,
    db: DbSession,
    payload: LoyaltyRecalculateRequest | None = Body(default=None),
) -> LoyaltyRecalculateResponse:
    if payload is not None and payload.activity_month is not None:
        closed_month = _normalize_month(payload.activity_month)
    else:
        closed_month = previous_activity_month()
    updated = recalculate_loyalty_for_all_users(db, closed_activity_month=closed_month)
    db.commit()
    admin_loyalty_recalc_total.inc()
    return LoyaltyRecalculateResponse(activity_month=closed_month, users_updated=updated)


@router.get("/users", response_model=list[UserBalanceAdminItem])
def list_user_balances(
    _admin: AdminUser,
    db: DbSession,
    limit: int = 50,
    offset: int = 0,
) -> list[UserBalanceAdminItem]:
    limit = min(max(limit, 1), 200)
    offset = max(offset, 0)
    users = list_users_with_balances(db, limit=limit, offset=offset)
    return [UserBalanceAdminItem.model_validate(user_to_balance_item(u)) for u in users]
