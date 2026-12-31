"""Admin, human review queue, notary/NGO dashboard & differentially private analytics router."""

from __future__ import annotations

import math
import random

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from apps.api.app.core.config import get_settings
from apps.api.app.core.database import get_db
from apps.api.app.core.deps import get_current_user
from apps.api.app.models import (
    Agreement,
    Appeal,
    AuditLog,
    Credential,
    Document,
    Issuer,
    MerkleBatch,
    Transfer,
    User,
)
from apps.api.app.services.audit import log_audit

router = APIRouter(prefix="/admin", tags=["admin"])


class ReviewResolveIn(BaseModel):
    decision: str  # approved | rejected
    note: str = "Reviewed by human operator."


def _laplace_noise(scale: float) -> float:
    u = random.uniform(-0.5, 0.5)
    return -scale * math.copysign(1.0, u) * math.log(1.0 - 2.0 * abs(u))


@router.get("/metrics")
def get_metrics(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return {
        "users": db.query(User).filter(User.is_deleted.is_(False)).count(),
        "documents": db.query(Document).filter(Document.deleted_at.is_(None)).count(),
        "anchored_batches": db.query(MerkleBatch).count(),
        "agreements": db.query(Agreement).count(),
        "credentials": db.query(Credential).count(),
        "transfers": db.query(Transfer).count(),
        "pending_reviews": db.query(Document).filter(Document.review_status.in_(["needs_review", "appealed"])).count(),
        "open_appeals": db.query(Appeal).filter(Appeal.status == "open").count(),
    }


@router.get("/audit-logs")
def get_audit_logs(limit: int = 100, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(min(limit, 200)).all()
    return [
        {
            "id": a.id,
            "action": a.action,
            "entity_type": a.entity_type,
            "entity_id": a.entity_id,
            "summary": a.summary,
            "model_version": a.model_version,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        }
        for a in rows
    ]


@router.get("/reviews")
def list_review_queue(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    docs = (
        db.query(Document)
        .filter(Document.review_status.in_(["needs_review", "appealed"]), Document.deleted_at.is_(None))
        .all()
    )
    return [
        {
            "id": d.id,
            "title": d.title,
            "category": d.category,
            "forgery_score": d.forgery_score,
            "forgery_status": d.forgery_status,
            "forgery_reasons": d.forgery_reasons or [],
            "review_status": d.review_status,
        }
        for d in docs
    ]


@router.post("/reviews/{doc_id}/resolve")
def resolve_review(doc_id: str, body: ReviewResolveIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    if body.decision == "approved":
        doc.review_status = "approved"
        doc.forgery_status = "verified"
    else:
        doc.review_status = "flagged_confirmed"
    for ap in db.query(Appeal).filter(Appeal.document_id == doc.id, Appeal.status == "open").all():
        ap.status = "resolved"
        ap.reviewer_note = body.note[:400]
    log_audit(db, action="admin.review_resolved", entity_type="document", entity_id=doc.id, actor_id=user.id, summary=f"Human review: {body.decision}")
    db.commit()
    return {"id": doc.id, "review_status": doc.review_status}


@router.post("/issuers/{issuer_id}/allowlist")
def toggle_issuer_allowlist(issuer_id: str, allowed: bool = True, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    issuer = db.query(Issuer).filter(Issuer.id == issuer_id).first()
    if not issuer:
        raise HTTPException(status_code=404, detail="Issuer not found")
    issuer.allowlisted = allowed
    db.commit()
    return {"id": issuer.id, "allowlisted": issuer.allowlisted}


@router.get("/ngo/overview")
def ngo_overview(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    users = db.query(User).filter(User.is_deleted.is_(False)).all()
    docs = db.query(Document).filter(Document.deleted_at.is_(None)).all()
    return {
        "assisted_citizens": len(users),
        "records_protected": len(docs),
        "verified_ratio": round(
            sum(1 for d in docs if d.forgery_status == "verified") / max(1, len(docs)), 2
        ),
        "mode_breakdown": {
            "beginner": sum(1 for u in users if u.mode == "beginner"),
            "intermediate": sum(1 for u in users if u.mode == "intermediate"),
            "pro": sum(1 for u in users if u.mode == "pro"),
        },
        "recent_citizens": [
            {
                "id": u.id,
                "display_name": u.display_name,
                "mode": u.mode,
                "locale": u.locale,
                "onboarded": u.onboarded,
            }
            for u in users[:10]
        ],
    }


@router.get("/ngo/dp-stats")
def ngo_differential_privacy_stats(db: Session = Depends(get_db)):
    """Differentially private aggregated counts (Laplace mechanism, epsilon from config)."""
    eps = max(0.1, get_settings().DP_EPSILON)
    scale = 1.0 / eps
    docs = db.query(Document).filter(Document.deleted_at.is_(None)).all()
    cats: dict[str, int] = {}
    for d in docs:
        cats[d.category] = cats.get(d.category, 0) + 1
    noisy = {k: max(0, round(v + _laplace_noise(scale))) for k, v in cats.items()}
    return {
        "privacy_guarantee": f"Laplace differential privacy (epsilon={eps})",
        "note": "Aggregated counts include calibrated noise to protect individual citizen privacy.",
        "noisy_category_counts": noisy,
    }
