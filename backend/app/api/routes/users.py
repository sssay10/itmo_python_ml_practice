"""Current user profile."""

from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.db.models.wallet import Wallet
from app.schemas.auth import UserMeResponse

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserMeResponse)
def read_me(user: CurrentUser, db: DbSession) -> UserMeResponse:
    wallet = db.get(Wallet, user.id)
    balance = wallet.balance_credits if wallet else 0
    return UserMeResponse(
        id=user.id,
        email=user.email,
        role=user.role.value,
        created_at=user.created_at,
        balance_credits=balance,
    )
