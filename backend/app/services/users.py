"""User registration and authentication."""

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password, verify_password
from app.db.models.loyalty_tier import LoyaltyTier
from app.db.models.user import User
from app.db.models.user_loyalty import UserLoyaltyState
from app.db.models.wallet import Wallet
from app.services.loyalty import activity_month_for_timestamp


def register_user(db: Session, *, email: str, password: str) -> User:
    normalized = email.strip().lower()
    existing = db.scalars(select(User).where(User.email == normalized)).first()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    user = User(email=normalized, password_hash=hash_password(password))
    db.add(user)
    db.flush()

    db.add(Wallet(user_id=user.id, balance_credits=settings.welcome_credits))

    bronze = db.scalars(select(LoyaltyTier).where(LoyaltyTier.code == "bronze")).first()
    if bronze is not None:
        month = activity_month_for_timestamp()
        db.add(
            UserLoyaltyState(
                user_id=user.id,
                loyalty_tier_id=bronze.id,
                discount_percent_cached=bronze.discount_percent,
                activity_month_used=month,
            )
        )

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Could not create user",
        ) from exc

    db.refresh(user)
    return user


def authenticate_user(db: Session, *, email: str, password: str) -> User:
    normalized = email.strip().lower()
    user = db.scalars(select(User).where(User.email == normalized)).first()
    if user is None or not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Inactive user")
    return user
