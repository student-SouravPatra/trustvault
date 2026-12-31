"""Smart agreements, dual/threshold e-signatures, optional escrow & dispute timeline router."""

from __future__ import annotations

import hashlib
import json
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from apps.api.app.chain.adapter import get_chain_adapter
from apps.api.app.core.database import get_db
from apps.api.app.core.deps import get_current_user
from apps.api.app.core.security import hash_value
from apps.api.app.ml.assistant import AGREEMENT_TEMPLATES, draft_agreement
from apps.api.app.models import Agreement, DisputeEvent, Escrow, Signature, User
from apps.api.app.services.audit import log_audit, notify_user

router = APIRouter(prefix="/agreements", tags=["agreements"])


class AgreementCreateIn(BaseModel):
    template_type: str = "rent"
    title: Optional[str] = None
    summary: Optional[str] = None
    amount_inr: float = 10000.0
    deposit_inr: Optional[float] = None
    counterparty_phone: Optional[str] = None
    clauses: Optional[list[dict[str, str]]] = None
    parties: Optional[list[str]] = None
    signature_threshold: int = 2
    enable_escrow: bool = False


class DisputeIn(BaseModel):
    note: str
    evidence_hash: Optional[str] = None


class ResolveIn(BaseModel):
    release_to_party_b: bool = True
    note: str = "Resolved after reviewing timeline evidence."


def _compute_content_hash(title: str, clauses: list[dict[str, Any]]) -> str:
    payload = json.dumps({"title": title, "clauses": clauses}, sort_keys=True, separators=(",", ":"))
    return "0x" + hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _serialize_agreement(ag: Agreement, db: Session) -> dict:
    sigs = db.query(Signature).filter(Signature.agreement_id == ag.id).all()
    esc = db.query(Escrow).filter(Escrow.agreement_id == ag.id).first()
    return {
        "id": ag.id,
        "template_type": ag.template_type,
        "title": ag.title,
        "summary": ag.summary,
        "clauses": ag.clauses or [],
        "parties": ag.parties or [],
        "signature_threshold": ag.signature_threshold,
        "signatures_count": len(sigs),
        "signatures": [
            {
                "signer_id": s.signer_id,
                "signer_address": s.signer_address,
                "signed_hash": s.signed_hash,
                "signed_at": s.created_at.isoformat() if s.created_at else None,
            }
            for s in sigs
        ],
        "content_hash": ag.content_hash,
        "chain_agreement_id": ag.chain_agreement_id,
        "tx_hash": ag.tx_hash,
        "status": ag.status,
        "escrow": {
            "amount_inr": esc.amount_inr,
            "state": esc.state,
            "tx_hash": esc.tx_hash,
            "resolution_note": esc.resolution_note,
        }
        if esc
        else None,
        "created_at": ag.created_at.isoformat() if ag.created_at else None,
    }


@router.get("/templates")
def list_templates():
    return [
        {"id": k, "title": v["title"], "summary": v["summary"], "clause_count": len(v["clauses"])}
        for k, v in AGREEMENT_TEMPLATES.items()
    ]


@router.get("/")
def list_agreements(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Agreement)
        .filter((Agreement.creator_id == user.id) | (Agreement.counterparty_id == user.id))
        .order_by(Agreement.created_at.desc())
        .all()
    )
    return [_serialize_agreement(a, db) for a in rows]


@router.post("/")
def create_agreement(body: AgreementCreateIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    draft = draft_agreement(body.template_type, amount=body.amount_inr, deposit=body.deposit_inr)
    title = body.title or draft["title"]
    clauses = body.clauses or draft["clauses"]
    content_hash = _compute_content_hash(title, clauses)

    counterparty = None
    if body.counterparty_phone:
        ph = hash_value(body.counterparty_phone.strip().replace(" ", ""))
        counterparty = db.query(User).filter(User.phone_hash == ph).first()

    chain_info = get_chain_adapter().record_agreement_hash(
        content_hash,
        user.smart_account_address,
        counterparty.smart_account_address if counterparty else "0x0000000000000000000000000000000000000000",
    )

    ag = Agreement(
        creator_id=user.id,
        counterparty_id=counterparty.id if counterparty else None,
        counterparty_phone=body.counterparty_phone,
        template_type=body.template_type,
        title=title[:180],
        summary=body.summary or draft["summary"],
        clauses=clauses,
        parties=body.parties or [user.display_name, body.counterparty_phone or "Counterparty"],
        signature_threshold=max(1, body.signature_threshold),
        content_hash=content_hash,
        chain_agreement_id=chain_info["chain_agreement_id"],
        tx_hash=chain_info["tx_hash"],
        status="pending_signature",
    )
    db.add(ag)
    db.flush()

    # Creator auto-signs on creation
    sig_hex = "0x" + hashlib.sha256(f"{user.smart_account_address}:{content_hash}".encode()).hexdigest()
    db.add(
        Signature(
            agreement_id=ag.id,
            signer_id=user.id,
            signer_address=user.smart_account_address,
            signed_hash=content_hash,
            signature_hex=sig_hex,
        )
    )
    db.add(
        DisputeEvent(
            agreement_id=ag.id,
            actor_id=user.id,
            event_type="created",
            note=f"Agreement created and signed by {user.display_name}.",
            evidence_hash=content_hash,
        )
    )
    if body.enable_escrow:
        db.add(Escrow(agreement_id=ag.id, amount_inr=body.amount_inr, state="none"))

    user.usage_count += 1
    log_audit(db, action="agreement.created", entity_type="agreement", entity_id=ag.id, actor_id=user.id, summary=f"Created {body.template_type} agreement")
    db.commit()
    return _serialize_agreement(ag, db)


@router.get("/{agreement_id}")
def get_agreement(agreement_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ag = db.query(Agreement).filter(Agreement.id == agreement_id).first()
    if not ag:
        raise HTTPException(status_code=404, detail="Agreement not found")
    return _serialize_agreement(ag, db)


@router.post("/{agreement_id}/sign")
def sign_agreement(agreement_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ag = db.query(Agreement).filter(Agreement.id == agreement_id).first()
    if not ag:
        raise HTTPException(status_code=404, detail="Agreement not found")

    existing = (
        db.query(Signature)
        .filter(Signature.agreement_id == ag.id, Signature.signer_id == user.id)
        .first()
    )
    if not existing:
        sig_hex = "0x" + hashlib.sha256(f"{user.smart_account_address}:{ag.content_hash}:{user.id}".encode()).hexdigest()
        db.add(
            Signature(
                agreement_id=ag.id,
                signer_id=user.id,
                signer_address=user.smart_account_address,
                signed_hash=ag.content_hash,
                signature_hex=sig_hex,
            )
        )
        db.flush()

    sig_count = db.query(Signature).filter(Signature.agreement_id == ag.id).count()
    if sig_count >= ag.signature_threshold and ag.status == "pending_signature":
        ag.status = "active"
        notify_user(db, user_id=ag.creator_id, title="Agreement active", body=f"'{ag.title}' reached required signatures.")

    db.add(
        DisputeEvent(
            agreement_id=ag.id,
            actor_id=user.id,
            event_type="signed",
            note=f"Signed by {user.display_name} ({sig_count}/{ag.signature_threshold}).",
            evidence_hash=ag.content_hash,
        )
    )
    db.commit()
    return _serialize_agreement(ag, db)


@router.post("/{agreement_id}/escrow/fund")
def fund_escrow(agreement_id: str, amount_inr: float = 10000.0, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ag = db.query(Agreement).filter(Agreement.id == agreement_id).first()
    if not ag:
        raise HTTPException(status_code=404, detail="Agreement not found")
    esc = db.query(Escrow).filter(Escrow.agreement_id == ag.id).first()
    if not esc:
        esc = Escrow(agreement_id=ag.id, amount_inr=amount_inr, state="none")
        db.add(esc)
    esc.amount_inr = amount_inr
    esc.state = "funded"
    esc.tx_hash = "0x" + hashlib.sha256(f"fund:{ag.id}:{amount_inr}".encode()).hexdigest()
    db.add(
        DisputeEvent(
            agreement_id=ag.id,
            actor_id=user.id,
            event_type="escrow_funded",
            note=f"Optional escrow funded with Rs. {int(amount_inr):,} (protected until release).",
            evidence_hash=esc.tx_hash,
        )
    )
    db.commit()
    return _serialize_agreement(ag, db)


@router.post("/{agreement_id}/escrow/release")
def release_escrow(agreement_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ag = db.query(Agreement).filter(Agreement.id == agreement_id).first()
    if not ag:
        raise HTTPException(status_code=404, detail="Agreement not found")
    esc = db.query(Escrow).filter(Escrow.agreement_id == ag.id).first()
    if not esc:
        raise HTTPException(status_code=400, detail="No escrow attached to this agreement")
    esc.state = "released"
    ag.status = "completed"
    db.add(
        DisputeEvent(
            agreement_id=ag.id,
            actor_id=user.id,
            event_type="escrow_released",
            note=f"Escrow of Rs. {int(esc.amount_inr):,} released by {user.display_name}.",
        )
    )
    db.commit()
    return _serialize_agreement(ag, db)


@router.post("/{agreement_id}/escrow/dispute")
def open_dispute(agreement_id: str, body: DisputeIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ag = db.query(Agreement).filter(Agreement.id == agreement_id).first()
    if not ag:
        raise HTTPException(status_code=404, detail="Agreement not found")
    ag.status = "disputed"
    esc = db.query(Escrow).filter(Escrow.agreement_id == ag.id).first()
    if esc:
        esc.state = "disputed"
    db.add(
        DisputeEvent(
            agreement_id=ag.id,
            actor_id=user.id,
            event_type="dispute_opened",
            note=body.note[:600],
            evidence_hash=body.evidence_hash,
        )
    )
    db.commit()
    return _serialize_agreement(ag, db)


@router.post("/{agreement_id}/escrow/resolve")
def resolve_dispute(agreement_id: str, body: ResolveIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ag = db.query(Agreement).filter(Agreement.id == agreement_id).first()
    if not ag:
        raise HTTPException(status_code=404, detail="Agreement not found")
    esc = db.query(Escrow).filter(Escrow.agreement_id == ag.id).first()
    if esc:
        esc.state = "released" if body.release_to_party_b else "refunded"
        esc.resolution_note = body.note[:400]
        esc.arbitrator_id = user.id
    ag.status = "completed"
    db.add(
        DisputeEvent(
            agreement_id=ag.id,
            actor_id=user.id,
            event_type="dispute_resolved",
            note=f"Resolved: {'Released to counterparty' if body.release_to_party_b else 'Refunded to creator'}. {body.note}",
        )
    )
    db.commit()
    return _serialize_agreement(ag, db)


@router.get("/{agreement_id}/timeline")
def get_timeline(agreement_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    events = (
        db.query(DisputeEvent)
        .filter(DisputeEvent.agreement_id == agreement_id)
        .order_by(DisputeEvent.created_at.asc())
        .all()
    )
    return [
        {
            "id": e.id,
            "event_type": e.event_type,
            "note": e.note,
            "evidence_hash": e.evidence_hash,
            "created_at": e.created_at.isoformat() if e.created_at else None,
        }
        for e in events
    ]
