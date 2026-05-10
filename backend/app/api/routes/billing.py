"""Billing stubs: internal top-up and transaction history."""

from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession
from app.db.enums import TransactionType
from app.metrics_business import billing_topup_credits_total, billing_topup_requests_total
from app.db.models.transaction import Transaction
from app.db.models.wallet import Wallet
from app.schemas.predictions import TopUpRequest, TopUpResponse, TransactionItem

router = APIRouter(prefix="/billing", tags=["billing"])


@router.post("/topup", response_model=TopUpResponse)
def stub_topup(payload: TopUpRequest, db: DbSession, user: CurrentUser) -> TopUpResponse:
    wallet = db.get(Wallet, user.id, with_for_update=True)
    if wallet is None:
        wallet = Wallet(user_id=user.id, balance_credits=0)
        db.add(wallet)
        db.flush()

    wallet.balance_credits += payload.amount_credits
    txn = Transaction(
        user_id=user.id,
        amount_credits=payload.amount_credits,
        type=TransactionType.TOPUP,
        note=payload.reference,
        extra={"stub": True},
    )
    db.add(txn)
    db.commit()
    db.refresh(wallet)
    db.refresh(txn)
    billing_topup_requests_total.inc()
    billing_topup_credits_total.inc(payload.amount_credits)
    return TopUpResponse(new_balance=wallet.balance_credits, transaction_id=txn.id)


@router.get("/transactions", response_model=list[TransactionItem])
def list_transactions(db: DbSession, user: CurrentUser, limit: int = 50) -> list[TransactionItem]:
    limit = min(max(limit, 1), 200)
    rows = db.scalars(
        select(Transaction)
        .where(Transaction.user_id == user.id)
        .order_by(Transaction.created_at.desc())
        .limit(limit)
    ).all()
    return [
        TransactionItem(
            id=r.id,
            amount_credits=r.amount_credits,
            type=r.type.value,
            created_at=r.created_at,
            prediction_job_id=r.prediction_job_id,
        )
        for r in rows
    ]
