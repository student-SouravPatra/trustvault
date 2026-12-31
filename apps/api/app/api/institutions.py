"""Institution portal router: API keys, bulk verification & mock usage billing."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from apps.api.app.core.database import get_db
from apps.api.app.core.deps import get_current_user
from apps.api.app.core.security import generate_api_key, utcnow
from apps.api.app.models import ApiKey, Document, Institution, User
from apps.api.app.services.audit import log_audit

router = APIRouter(prefix="/institutions", tags=["institutions"])


class ApiKeyCreateIn(BaseModel):
    name: str
    scopes: list[str] = ["verify:read"]


class BulkVerifyIn(BaseModel):
    hashes: list[str]


def _get_or_create_inst(db: Session, user: User) -> Institution:
    inst = db.query(Institution).filter(Institution.owner_user_id == user.id).first()
    if not inst:
        inst = Institution(
            owner_user_id=user.id,
            name=f"{user.display_name} Verification Desk",
            category="lender",
            billing_plan="free_pilot",
            verification_quota=5000,
        )
        db.add(inst)
        db.flush()
    return inst


@router.get("/profile")
def get_institution_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    inst = _get_or_create_inst(db, user)
    db.commit()
    return {
        "id": inst.id,
        "name": inst.name,
        "category": inst.category,
        "kyc_status": inst.kyc_status,
        "billing_plan": inst.billing_plan,
        "verifications_used": inst.verifications_used,
        "verification_quota": inst.verification_quota,
        "mock_cost_per_verify_inr": 0.50,
        "estimated_bill_inr": round(inst.verifications_used * 0.50, 2),
    }


@router.get("/api-keys")
def list_api_keys(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    inst = _get_or_create_inst(db, user)
    rows = db.query(ApiKey).filter(ApiKey.institution_id == inst.id).order_by(ApiKey.created_at.desc()).all()
    return [
        {
            "id": k.id,
            "name": k.name,
            "key_prefix": k.key_prefix,
            "scopes": k.scopes or [],
            "revoked": k.revoked_at is not None,
            "created_at": k.created_at.isoformat() if k.created_at else None,
        }
        for k in rows
    ]


@router.post("/api-keys")
def create_api_key(body: ApiKeyCreateIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    inst = _get_or_create_inst(db, user)
    raw, prefix, key_hash = generate_api_key()
    ak = ApiKey(
        institution_id=inst.id,
        name=body.name[:100],
        key_prefix=prefix,
        key_hash=key_hash,
        scopes=body.scopes,
    )
    db.add(ak)
    log_audit(db, action="institution.api_key_created", entity_type="api_key", actor_id=user.id, summary=f"Created API key {prefix}...")
    db.commit()
    return {"id": ak.id, "name": ak.name, "key_prefix": prefix, "api_key_once": raw}


@router.delete("/api-keys/{key_id}")
def revoke_api_key(key_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    inst = _get_or_create_inst(db, user)
    ak = db.query(ApiKey).filter(ApiKey.id == key_id, ApiKey.institution_id == inst.id).first()
    if not ak:
        raise HTTPException(status_code=404, detail="API key not found")
    ak.revoked_at = utcnow()
    db.commit()
    return {"status": "revoked"}


@router.post("/bulk-verify")
def bulk_verify(body: BulkVerifyIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    inst = _get_or_create_inst(db, user)
    results = []
    for raw_h in body.hashes[:100]:
        h = raw_h.strip()
        if not h.startswith("0x"):
            h = "0x" + h
        doc = db.query(Document).filter(Document.salted_hash == h).first()
        if not doc:
            results.append({"hash": h, "status": "altered", "label": "Not found / Altered"})
        elif doc.revoked or doc.deleted_at is not None:
            results.append({"hash": h, "status": "revoked", "label": "Revoked"})
        else:
            results.append({"hash": h, "status": "authentic", "label": "Verified", "category": doc.category})
    inst.verifications_used += len(results)
    db.commit()
    return {"count": len(results), "results": results, "verifications_used": inst.verifications_used}


@router.get("/usage")
def get_usage(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    inst = _get_or_create_inst(db, user)
    return {
        "verifications_used": inst.verifications_used,
        "verification_quota": inst.verification_quota,
        "billing_plan": inst.billing_plan,
        "estimated_bill_inr": round(inst.verifications_used * 0.50, 2),
    }
