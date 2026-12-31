"""Users, profiles, DPDP export/delete, guardians & time-lock recovery router."""

from __future__ import annotations

from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from apps.api.app.core.database import get_db
from apps.api.app.core.deps import get_current_user
from apps.api.app.core.security import utcnow
from apps.api.app.models import (
    Agreement,
    Consent,
    Credential,
    Document,
    Guardian,
    Profile,
    RecoveryRequest,
    User,
)
from apps.api.app.services.audit import log_audit, notify_user
from apps.api.app.storage.adapter import get_storage

router = APIRouter(prefix="/users", tags=["users"])


class ProfileUpdateIn(BaseModel):
    display_name: Optional[str] = None
    locale: Optional[str] = None
    region: Optional[str] = None
    district: Optional[str] = None
    voice_enabled: Optional[bool] = None
    high_contrast: Optional[bool] = None
    font_scale: Optional[str] = None
    theme: Optional[str] = None
    low_data_mode: Optional[bool] = None
    encrypted_key_backup: Optional[str] = None


class ModeUpdateIn(BaseModel):
    mode: str


class GuardianCreateIn(BaseModel):
    label: str
    contact: str
    wallet_address: Optional[str] = None


class RecoveryInitIn(BaseModel):
    proposed_device: str
    timelock_hours: int = 48


def _suggest_mode(user: User) -> str:
    if user.usage_count >= 15:
        return "pro"
    if user.usage_count >= 4:
        return "intermediate"
    return "beginner"


@router.get("/me")
def get_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(Profile).filter(Profile.user_id == user.id).first()
    return {
        "id": user.id,
        "display_name": user.display_name,
        "phone_masked": user.phone[:3] + "****" + user.phone[-3:],
        "role": user.role,
        "mode": user.mode,
        "suggested_mode": _suggest_mode(user),
        "locale": user.locale,
        "did": user.did,
        "smart_account_address": user.smart_account_address,
        "onboarded": user.onboarded,
        "usage_count": user.usage_count,
        "profile": {
            "region": profile.region if profile else None,
            "district": profile.district if profile else None,
            "voice_enabled": profile.voice_enabled if profile else True,
            "high_contrast": profile.high_contrast if profile else False,
            "font_scale": profile.font_scale if profile else "100",
            "theme": profile.theme if profile else "light",
            "low_data_mode": profile.low_data_mode if profile else False,
            "has_key_backup": bool(profile and profile.encrypted_key_backup),
        },
    }


@router.patch("/me")
def update_me(body: ProfileUpdateIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(Profile).filter(Profile.user_id == user.id).first()
    if not profile:
        profile = Profile(user_id=user.id)
        db.add(profile)

    if body.display_name is not None:
        user.display_name = body.display_name[:120]
    if body.locale is not None:
        user.locale = body.locale[:10]
    for field in (
        "region",
        "district",
        "voice_enabled",
        "high_contrast",
        "font_scale",
        "theme",
        "low_data_mode",
        "encrypted_key_backup",
    ):
        val = getattr(body, field)
        if val is not None:
            setattr(profile, field, val)

    db.commit()
    return {"status": "updated"}


@router.patch("/me/mode")
def update_mode(body: ModeUpdateIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if body.mode not in ("beginner", "intermediate", "pro"):
        raise HTTPException(status_code=400, detail="Invalid mode")
    user.mode = body.mode
    log_audit(db, action="user.mode_changed", entity_type="user", entity_id=user.id, actor_id=user.id, summary=f"Switched UI mode to {body.mode}")
    db.commit()
    return {"mode": user.mode}


@router.get("/me/export")
def export_my_data(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """DPDP Act 2023 data portability export (metadata only; plaintext never stored on server)."""
    docs = db.query(Document).filter(Document.owner_id == user.id, Document.deleted_at.is_(None)).all()
    agreements = db.query(Agreement).filter(Agreement.creator_id == user.id).all()
    credentials = db.query(Credential).filter(Credential.holder_id == user.id).all()
    consents = db.query(Consent).filter(Consent.user_id == user.id).all()

    return {
        "exported_at": utcnow().isoformat(),
        "dpdp_note": "Documents are encrypted client-side. Export includes metadata and salted hashes only.",
        "user": {
            "id": user.id,
            "display_name": user.display_name,
            "mode": user.mode,
            "locale": user.locale,
            "did": user.did,
            "smart_account_address": user.smart_account_address,
        },
        "documents": [
            {"id": d.id, "title": d.title, "category": d.category, "salted_hash": d.salted_hash, "anchor_status": d.anchor_status}
            for d in docs
        ],
        "agreements": [
            {"id": a.id, "title": a.title, "status": a.status, "content_hash": a.content_hash}
            for a in agreements
        ],
        "credentials": [
            {"id": c.id, "type": c.credential_type, "vc_hash": c.vc_hash, "status": c.status}
            for c in credentials
        ],
        "consents": [
            {"id": c.id, "purpose": c.purpose, "granted": c.granted, "revoked_at": c.revoked_at.isoformat() if c.revoked_at else None}
            for c in consents
        ],
    }


@router.delete("/me")
def delete_my_account(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """DPDP effective erasure: deletes ciphertext objects & salts off-chain so on-chain hashes become unlinkable."""
    storage = get_storage()
    docs = db.query(Document).filter(Document.owner_id == user.id).all()
    for d in docs:
        storage.delete(d.storage_key)
        d.doc_salt = "erased"
        d.deleted_at = utcnow()
        d.ocr_fields = {}
    user.is_deleted = True
    user.is_active = False
    user.display_name = "Deleted User"
    user.phone = f"deleted-{user.id[:8]}"
    log_audit(db, action="user.dpdp_erasure", entity_type="user", entity_id=user.id, actor_id=user.id, summary="Executed DPDP effective erasure")
    db.commit()
    return {
        "status": "erased",
        "note": "Off-chain ciphertext and per-document salts erased. Existing on-chain hashes are now irreversibly unlinkable.",
    }


@router.get("/guardians")
def list_guardians(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Guardian).filter(Guardian.user_id == user.id, Guardian.status != "removed").all()
    reqs = (
        db.query(RecoveryRequest)
        .filter(RecoveryRequest.user_id == user.id)
        .order_by(RecoveryRequest.created_at.desc())
        .all()
    )
    return {
        "guardians": [
            {
                "id": g.id,
                "label": g.label,
                "contact_masked": g.contact_masked,
                "wallet_address": g.wallet_address,
                "status": g.status,
            }
            for g in rows
        ],
        "recovery_requests": [
            {
                "id": r.id,
                "proposed_device": r.proposed_device,
                "threshold": r.threshold,
                "approvals_count": len(r.approvals or []),
                "approvals": r.approvals or [],
                "execute_after": r.execute_after.isoformat(),
                "status": r.status,
            }
            for r in reqs
        ],
    }


@router.post("/guardians")
def add_guardian(body: GuardianCreateIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = body.contact.strip()
    masked = c[:3] + "****" + c[-3:] if len(c) > 6 else "***"
    g = Guardian(
        user_id=user.id,
        label=body.label[:80],
        contact_masked=masked,
        wallet_address=body.wallet_address,
        status="active",
    )
    db.add(g)
    log_audit(db, action="recovery.guardian_added", entity_type="guardian", actor_id=user.id, summary=f"Added trusted contact {body.label}")
    db.commit()
    db.refresh(g)
    return {"id": g.id, "label": g.label, "contact_masked": g.contact_masked, "status": g.status}


@router.delete("/guardians/{guardian_id}")
def remove_guardian(guardian_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    g = db.query(Guardian).filter(Guardian.id == guardian_id, Guardian.user_id == user.id).first()
    if not g:
        raise HTTPException(status_code=404, detail="Guardian not found")
    g.status = "removed"
    db.commit()
    return {"status": "removed"}


@router.post("/recovery/initiate")
def initiate_recovery(body: RecoveryInitIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    guardians = db.query(Guardian).filter(Guardian.user_id == user.id, Guardian.status == "active").all()
    if len(guardians) < 1:
        raise HTTPException(status_code=400, detail="Add at least one trusted contact before initiating recovery.")
    threshold = min(2, len(guardians))
    hours = max(1, body.timelock_hours)
    req = RecoveryRequest(
        user_id=user.id,
        proposed_device=body.proposed_device[:120],
        threshold=threshold,
        approvals=[],
        execute_after=utcnow() + timedelta(hours=hours),
        status="pending",
    )
    db.add(req)
    notify_user(
        db,
        user_id=user.id,
        title="Account recovery started",
        body=f"A recovery request for '{body.proposed_device}' was started with a {hours}-hour safety delay. Cancel anytime if this was not you.",
    )
    db.commit()
    db.refresh(req)
    return {
        "id": req.id,
        "threshold": req.threshold,
        "execute_after": req.execute_after.isoformat(),
        "status": req.status,
    }


@router.post("/recovery/{request_id}/approve")
def approve_recovery(request_id: str, guardian_label: str = "Trusted Contact", user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    req = db.query(RecoveryRequest).filter(RecoveryRequest.id == request_id, RecoveryRequest.user_id == user.id).first()
    if not req or req.status != "pending":
        raise HTTPException(status_code=404, detail="Active recovery request not found")
    approvals = list(req.approvals or [])
    if guardian_label not in approvals:
        approvals.append(guardian_label)
    req.approvals = approvals
    if len(approvals) >= req.threshold:
        req.status = "ready_after_timelock"
    db.commit()
    return {"id": req.id, "approvals": req.approvals, "status": req.status}


@router.post("/recovery/{request_id}/cancel")
def cancel_recovery(request_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    req = db.query(RecoveryRequest).filter(RecoveryRequest.id == request_id, RecoveryRequest.user_id == user.id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Recovery request not found")
    req.status = "cancelled"
    log_audit(db, action="recovery.cancelled", entity_type="recovery", entity_id=req.id, actor_id=user.id, summary="Owner cancelled recovery attempt")
    db.commit()
    return {"id": req.id, "status": req.status}
