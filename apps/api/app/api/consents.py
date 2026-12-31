"""Consent manager, expiring share links & access log router."""

from __future__ import annotations

import secrets
from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from apps.api.app.core.database import get_db
from apps.api.app.core.deps import get_current_user
from apps.api.app.core.security import utcnow
from apps.api.app.models import AccessLog, Consent, User
from apps.api.app.services.audit import log_audit

router = APIRouter(prefix="/consents", tags=["consents"])


class ConsentCreateIn(BaseModel):
    purpose: str
    recipient_label: Optional[str] = None
    document_id: Optional[str] = None
    expires_hours: int = 72


@router.get("/")
def list_consents(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Consent).filter(Consent.user_id == user.id).order_by(Consent.created_at.desc()).all()
    return [
        {
            "id": c.id,
            "purpose": c.purpose,
            "recipient_label": c.recipient_label,
            "document_id": c.document_id,
            "granted": c.granted and c.revoked_at is None,
            "share_token": c.share_token,
            "expires_at": c.expires_at.isoformat() if c.expires_at else None,
            "revoked_at": c.revoked_at.isoformat() if c.revoked_at else None,
            "created_at": c.created_at.isoformat() if c.created_at else None,
        }
        for c in rows
    ]


@router.post("/")
@router.post("/share")
def create_share_consent(body: ConsentCreateIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    token = secrets.token_urlsafe(18)
    c = Consent(
        user_id=user.id,
        purpose=body.purpose[:60],
        recipient_label=body.recipient_label,
        document_id=body.document_id,
        granted=True,
        share_token=token,
        expires_at=utcnow() + timedelta(hours=max(1, min(body.expires_hours, 720))),
    )
    db.add(c)
    log_audit(db, action="consent.granted", entity_type="consent", actor_id=user.id, summary=f"Created expiring share link for {body.recipient_label or body.purpose}")
    db.commit()
    db.refresh(c)
    return {
        "id": c.id,
        "share_token": c.share_token,
        "share_url": f"/verify/share/{c.share_token}",
        "expires_at": c.expires_at.isoformat() if c.expires_at else None,
    }


@router.delete("/{consent_id}")
def revoke_consent(consent_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = db.query(Consent).filter(Consent.id == consent_id, Consent.user_id == user.id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Consent record not found")
    c.granted = False
    c.revoked_at = utcnow()
    log_audit(db, action="consent.revoked", entity_type="consent", entity_id=c.id, actor_id=user.id, summary="Revoked share/consent link")
    db.commit()
    return {"id": c.id, "status": "revoked"}


@router.get("/access-logs")
def get_access_logs(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(AccessLog)
        .filter((AccessLog.owner_id == user.id) | (AccessLog.actor_id == user.id))
        .order_by(AccessLog.created_at.desc())
        .limit(100)
        .all()
    )
    return [
        {
            "id": a.id,
            "resource_type": a.resource_type,
            "resource_id": a.resource_id,
            "action": a.action,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        }
        for a in rows
    ]
