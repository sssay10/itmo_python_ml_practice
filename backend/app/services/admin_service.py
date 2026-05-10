"""Admin operations: loyalty tier edits, listing user balances."""

from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session, selectinload

from app.db.models.loyalty_tier import LoyaltyTier
from app.db.models.user import User
from app.db.models.user_loyalty import UserLoyaltyState
def get_tier_or_404(db: Session, tier_id: int) -> LoyaltyTier:
    tier = db.get(LoyaltyTier, tier_id)
    if tier is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tier not found")
    return tier


def update_loyalty_tier(
    db: Session,
    tier_id: int,
    *,
    display_name: str | None,
    min_successful_predictions_in_month: int | None,
    discount_percent: int | None,
) -> LoyaltyTier:
    tier = get_tier_or_404(db, tier_id)
    if display_name is not None:
        tier.display_name = display_name.strip()
    if min_successful_predictions_in_month is not None:
        tier.min_successful_predictions_in_month = min_successful_predictions_in_month
    discount_changed = False
    if discount_percent is not None:
        tier.discount_percent = discount_percent
        discount_changed = True

    if discount_changed:
        db.execute(
            update(UserLoyaltyState)
            .where(UserLoyaltyState.loyalty_tier_id == tier_id)
            .values(discount_percent_cached=tier.discount_percent)
        )

    db.commit()
    db.refresh(tier)
    return tier


def list_users_with_balances(db: Session, *, limit: int, offset: int) -> list[User]:
    return list(
        db.scalars(
            select(User)
            .options(
                selectinload(User.wallet),
                selectinload(User.loyalty_state).selectinload(UserLoyaltyState.tier),
            )
            .order_by(User.created_at.desc())
            .offset(offset)
            .limit(limit)
        ).all()
    )


def user_to_balance_item(user: User) -> dict:
    wallet = user.wallet
    balance = wallet.balance_credits if wallet is not None else 0
    tier_code = None
    disc = None
    if user.loyalty_state is not None:
        disc = user.loyalty_state.discount_percent_cached
        if user.loyalty_state.tier is not None:
            tier_code = user.loyalty_state.tier.code
    return {
        "id": user.id,
        "email": user.email,
        "role": user.role.value,
        "is_active": user.is_active,
        "balance_credits": balance,
        "loyalty_tier_code": tier_code,
        "discount_percent_cached": disc,
        "created_at": user.created_at,
    }
