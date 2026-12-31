"""Public one-tap verification router (no login required for verifiers)."""

from __future__ import annotations

import io
from typing import Any

import qrcode
from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from apps.api.app.chain.merkle import verify_merkle_proof
from apps.api.app.core.config import get_settings
from apps.api.app.core.database import get_db
from apps.api.app.identity.did_vc import verify_verifiable_credential
from apps.api.app.ml.zk import verify_selective_proof
from apps.api.app.models import Anchor, Credential, Document, Issuer, MerkleBatch
from apps.api.app.services.audit import log_access

router = APIRouter(prefix="/verify", tags=["verify-public"])


class VerifyProofIn(BaseModel):
    proof_bundle: dict[str, Any]


class VerifyCredentialIn(BaseModel):
    vc: dict[str, Any]


@router.get("/{salted_hash}")
def verify_hash_public(salted_hash: str, request: Request, db: Session = Depends(get_db)):
    clean = salted_hash.strip()
    if not clean.startswith("0x"):
        clean = "0x" + clean

    doc = db.query(Document).filter(Document.salted_hash == clean).first()
    if not doc:
        return {
            "status": "altered",
            "badge": "red",
            "label": "Not found or Altered",
            "salted_hash": clean,
            "message": "No matching TrustVault record exists for this fingerprint. The file may have been changed or never registered.",
        }

    anchor = db.query(Anchor).filter(Anchor.document_id == doc.id).first()
    batch = (
        db.query(MerkleBatch).filter(MerkleBatch.id == anchor.merkle_batch_id).first()
        if anchor and anchor.merkle_batch_id
        else None
    )

    log_access(
        db,
        resource_type="verification",
        resource_id=doc.id,
        action="public_verify",
        owner_id=doc.owner_id,
        client_ip=request.client.host if request.client else None,
    )
    db.commit()

    if doc.revoked or doc.deleted_at is not None or (anchor and anchor.revoked):
        return {
            "status": "revoked",
            "badge": "red",
            "label": "Revoked",
            "salted_hash": doc.salted_hash,
            "message": "This record was revoked or erased by its owner.",
            "category": doc.category,
        }

    merkle_ok = False
    if batch and anchor and anchor.leaf_hash:
        merkle_ok = verify_merkle_proof(anchor.leaf_hash, anchor.merkle_proof or [], batch.merkle_root)

    if doc.forgery_status in ("check_this", "altered") and doc.review_status != "approved":
        return {
            "status": "check_this",
            "badge": "amber",
            "label": "Check this",
            "salted_hash": doc.salted_hash,
            "category": doc.category,
            "title_hint": doc.title,
            "anchored": bool(batch),
            "merkle_verified": merkle_ok,
            "anchored_at": batch.anchored_at.isoformat() if batch and batch.anchored_at else None,
            "tx_hash": batch.tx_hash if batch else None,
            "message": "Record fingerprint matches, but the automated pre-check asked for human review.",
            "reasons": doc.forgery_reasons or [],
        }

    return {
        "status": "authentic",
        "badge": "green",
        "label": "Verified",
        "salted_hash": doc.salted_hash,
        "category": doc.category,
        "title_hint": doc.title,
        "anchored": bool(batch),
        "anchor_status": doc.anchor_status,
        "merkle_verified": merkle_ok if batch else None,
        "merkle_root": batch.merkle_root if batch else None,
        "chain_name": batch.chain_name if batch else None,
        "tx_hash": batch.tx_hash if batch else None,
        "block_number": batch.block_number if batch else None,
        "anchored_at": batch.anchored_at.isoformat() if batch and batch.anchored_at else None,
        "message": (
            "Authentic record verified against the tamper-proof ledger. Zero personal data is exposed."
            if batch
            else "Authentic record saved in TrustVault and queued for the next ledger batch."
        ),
    }


@router.get("/qr/{salted_hash}")
def verify_qr_png(salted_hash: str):
    s = get_settings()
    url = f"http://localhost:3000/verify/{salted_hash}" if s.APP_ENV == "development" else f"https://trustvault.local/verify/{salted_hash}"
    img = qrcode.make(url, box_size=8, border=2)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return Response(content=buf.getvalue(), media_type="image/png")


@router.post("/proof")
def verify_zk_public(body: VerifyProofIn):
    ok, message = verify_selective_proof(body.proof_bundle)
    return {
        "valid": ok,
        "status": "authentic" if ok else "altered",
        "message": message,
        "public_signals": body.proof_bundle.get("public_signals", {}),
    }


@router.post("/credential")
def verify_vc_public(body: VerifyCredentialIn, db: Session = Depends(get_db)):
    ok, message = verify_verifiable_credential(body.vc)
    issuer_did = (
        body.vc.get("issuer", {}).get("id")
        if isinstance(body.vc.get("issuer"), dict)
        else str(body.vc.get("issuer", ""))
    )
    issuer = db.query(Issuer).filter(Issuer.did == issuer_did).first()
    cred_id = body.vc.get("id")
    revoked = False
    if cred_id:
        for row in db.query(Credential).filter(Credential.status == "revoked").all():
            if row.vc_json.get("id") == cred_id:
                revoked = True
                break
    return {
        "valid": ok and not revoked,
        "status": "revoked" if revoked else ("authentic" if ok else "altered"),
        "issuer_allowlisted": bool(issuer and issuer.allowlisted),
        "issuer_name": issuer.name if issuer else "External Issuer",
        "revoked": revoked,
        "message": "Credential has been revoked by the issuer." if revoked else message,
    }
