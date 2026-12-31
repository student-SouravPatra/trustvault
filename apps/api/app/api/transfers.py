"""Remittance rail (mock provider), fee comparison, cash-out partners & IsolationForest fraud check."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Header
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from apps.api.app.core.database import get_db
from apps.api.app.core.deps import get_current_user
from apps.api.app.ml.fraud import score_transfer
from apps.api.app.models import Transfer, User
from apps.api.app.services.audit import log_audit, notify_user
from apps.api.app.services.providers import CASH_OUT_PARTNERS, get_remittance_provider

router = APIRouter(prefix="/transfers", tags=["transfers"])


class TransferCreateIn(BaseModel):
    recipient_name: str = Field(min_length=2, max_length=120)
    recipient_phone: str = Field(min_length=8, max_length=24)
    corridor: str = "AED-INR"
    amount_source: float = Field(gt=0, le=100000)
    rail: str = "upi_mock"
    payout_partner: str = "JanSeva Cooperative Center"
    is_new_recipient: bool = False


@router.get("/quote")
def get_quote(corridor: str = "AED-INR", amount_source: float = 500.0, rail: str = "upi_mock"):
    q = get_remittance_provider().quote(corridor, max(1.0, amount_source), rail)
    return {
        "corridor": q.corridor,
        "rail": q.rail,
        "amount_source": q.amount_source,
        "source_currency": q.source_currency,
        "fx_rate": q.fx_rate,
        "amount_inr": q.amount_inr,
        "fee_inr": q.fee_inr,
        "traditional_fee_inr": q.traditional_fee_inr,
        "savings_inr": q.savings_inr,
        "eta_minutes": q.eta_minutes,
        "mock_provider": True,
    }


@router.get("/partners")
def list_partners():
    return CASH_OUT_PARTNERS


@router.get("/")
def list_transfers(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Transfer)
        .filter(Transfer.sender_id == user.id)
        .order_by(Transfer.created_at.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": t.id,
            "recipient_name": t.recipient_name,
            "recipient_phone_masked": t.recipient_phone[:3] + "****" + t.recipient_phone[-2:],
            "corridor": t.corridor,
            "rail": t.rail,
            "amount_inr": t.amount_inr,
            "fee_inr": t.fee_inr,
            "traditional_fee_inr": t.traditional_fee_inr,
            "savings_inr": round(max(0.0, t.traditional_fee_inr - t.fee_inr), 2),
            "payout_partner": t.payout_partner,
            "fraud_score": t.fraud_score,
            "fraud_flagged": t.fraud_flagged,
            "fraud_reasons": t.fraud_reasons or [],
            "status": t.status,
            "created_at": t.created_at.isoformat() if t.created_at else None,
        }
        for t in rows
    ]


@router.post("/")
def create_transfer(
    body: TransferCreateIn,
    idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if idempotency_key:
        existing = db.query(Transfer).filter(Transfer.idempotency_key == idempotency_key).first()
        if existing:
            return {"id": existing.id, "status": existing.status, "idempotent_replay": True}

    q = get_remittance_provider().quote(body.corridor, body.amount_source, body.rail)
    day_ago = datetime.now(timezone.utc) - timedelta(hours=24)
    recent_count = (
        db.query(Transfer)
        .filter(Transfer.sender_id == user.id, Transfer.created_at >= day_ago)
        .count()
    )
    now_hour = datetime.now(timezone.utc).hour
    fraud = score_transfer(
        amount_inr=q.amount_inr,
        hour_of_day=now_hour,
        is_new_recipient=body.is_new_recipient,
        tx_count_24h=recent_count + 1,
    )

    tx = Transfer(
        sender_id=user.id,
        recipient_name=body.recipient_name,
        recipient_phone=body.recipient_phone,
        corridor=q.corridor,
        rail=q.rail,
        amount_inr=q.amount_inr,
        fee_inr=q.fee_inr,
        traditional_fee_inr=q.traditional_fee_inr,
        fx_rate=q.fx_rate,
        payout_partner=body.payout_partner,
        fraud_score=fraud["score"],
        fraud_flagged=fraud["flagged"],
        fraud_reasons=fraud["reasons"],
        fraud_model_version=fraud["model_version"],
        status="hold_for_review" if fraud["flagged"] else "completed",
        idempotency_key=idempotency_key,
    )
    db.add(tx)
    user.usage_count += 1
    notify_user(
        db,
        user_id=user.id,
        title="Transfer queued for review" if fraud["flagged"] else "Transfer sent (mock)",
        body=f"Rs. {int(q.amount_inr):,} to {body.recipient_name} — saved Rs. {int(q.savings_inr):,} vs traditional rail.",
    )
    log_audit(
        db,
        action="transfer.created",
        entity_type="transfer",
        actor_id=user.id,
        model_version=fraud["model_version"],
        summary=f"Remittance {q.corridor} Rs. {q.amount_inr} (flagged={fraud['flagged']})",
    )
    db.commit()
    db.refresh(tx)
    return {
        "id": tx.id,
        "amount_inr": tx.amount_inr,
        "fee_inr": tx.fee_inr,
        "traditional_fee_inr": tx.traditional_fee_inr,
        "savings_inr": q.savings_inr,
        "fraud_check": fraud,
        "status": tx.status,
    }
