"""W3C Verifiable Credentials & Issuer Registry router."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from apps.api.app.core.database import get_db
from apps.api.app.core.deps import get_current_user
from apps.api.app.core.security import utcnow
from apps.api.app.identity.did_vc import (
    generate_did_key,
    issue_verifiable_credential,
    verify_verifiable_credential,
)
from apps.api.app.models import Credential, Issuer, User
from apps.api.app.services.audit import log_audit, notify_user

router = APIRouter(prefix="/credentials", tags=["credentials"])


class IssuerCreateIn(BaseModel):
    name: str
    category: str = "university"


class CredentialIssueIn(BaseModel):
    issuer_id: str
    credential_type: str = "Education"
    claims: dict[str, Any] = {}
    valid_days: int = 365


class CredentialVerifyIn(BaseModel):
    vc: dict[str, Any]


@router.get("/issuers")
def list_issuers(db: Session = Depends(get_db)):
    rows = db.query(Issuer).order_by(Issuer.name.asc()).all()
    return [
        {
            "id": i.id,
            "name": i.name,
            "category": i.category,
            "did": i.did,
            "allowlisted": i.allowlisted,
            "verified_on_chain": i.verified_on_chain,
        }
        for i in rows
    ]


@router.post("/issuers")
def create_issuer(body: IssuerCreateIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    did, priv_pem, pub_pem = generate_did_key()
    issuer = Issuer(
        name=body.name[:160],
        category=body.category,
        did=did,
        public_key_pem=pub_pem,
        private_key_ref=priv_pem,  # Dev-only; use KMS/HSM in production
        allowlisted=True,
        verified_on_chain=True,
    )
    db.add(issuer)
    db.commit()
    db.refresh(issuer)
    return {"id": issuer.id, "name": issuer.name, "did": issuer.did, "category": issuer.category}


@router.get("/")
def list_my_credentials(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Credential)
        .filter(Credential.holder_id == user.id)
        .order_by(Credential.created_at.desc())
        .all()
    )
    issuers = {i.id: i for i in db.query(Issuer).all()}
    return [
        {
            "id": c.id,
            "credential_type": c.credential_type,
            "vc_hash": c.vc_hash,
            "issuer_name": issuers[c.issuer_id].name if c.issuer_id in issuers else "Issuer",
            "issuer_did": issuers[c.issuer_id].did if c.issuer_id in issuers else "",
            "status": c.status,
            "vc_json": c.vc_json,
            "created_at": c.created_at.isoformat() if c.created_at else None,
        }
        for c in rows
    ]


@router.post("/issue")
def issue_credential(body: CredentialIssueIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    issuer = db.query(Issuer).filter(Issuer.id == body.issuer_id).first()
    if not issuer or not issuer.allowlisted:
        raise HTTPException(status_code=404, detail="Active allowlisted issuer not found")

    if not issuer.private_key_ref:
        did, priv_pem, pub_pem = generate_did_key()
        issuer.did = did
        issuer.private_key_ref = priv_pem
        issuer.public_key_pem = pub_pem

    holder_did = user.did or generate_did_key()[0]
    if not user.did:
        user.did = holder_did

    default_claims = {
        "Education": {"degree": "B.Sc. Computer Science", "institution": issuer.name, "graduationYear": 2024},
        "Employment": {"role": "Verified Staff", "employer": issuer.name, "status": "active"},
        "Income": {"annualBandINR": "Rs. 2.4L - 4.0L", "verifiedBy": issuer.name},
    }
    claims = body.claims or default_claims.get(body.credential_type, {"verified": True})

    vc, vc_hash = issue_verifiable_credential(
        issuer_did=issuer.did,
        issuer_name=issuer.name,
        issuer_private_key_pem=issuer.private_key_ref,
        holder_did=holder_did,
        credential_type=body.credential_type,
        claims=claims,
        valid_days=body.valid_days,
    )
    cred = Credential(
        holder_id=user.id,
        issuer_id=issuer.id,
        credential_type=body.credential_type,
        vc_hash=vc_hash,
        vc_json=vc,
        status="active",
    )
    db.add(cred)
    notify_user(db, user_id=user.id, title="New proof added", body=f"{issuer.name} issued your {body.credential_type} credential.")
    log_audit(db, action="credential.issued", entity_type="credential", actor_id=user.id, summary=f"Issued {body.credential_type} VC from {issuer.name}")
    db.commit()
    db.refresh(cred)
    return {"id": cred.id, "vc_hash": vc_hash, "vc_json": vc, "status": cred.status}


@router.post("/{cred_id}/revoke")
def revoke_credential(cred_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    cred = db.query(Credential).filter(Credential.id == cred_id).first()
    if not cred:
        raise HTTPException(status_code=404, detail="Credential not found")
    cred.status = "revoked"
    cred.revoked_at = utcnow()
    log_audit(db, action="credential.revoked", entity_type="credential", entity_id=cred.id, actor_id=user.id, summary="Credential revoked")
    db.commit()
    return {"id": cred.id, "status": cred.status}


@router.post("/verify")
def verify_vc(body: CredentialVerifyIn):
    ok, message = verify_verifiable_credential(body.vc)
    return {"valid": ok, "message": message}
