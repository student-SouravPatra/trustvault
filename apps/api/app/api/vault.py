"""Encrypted document vault router (client-side AES-GCM ciphertext storage + OCR/forgery pre-check)."""

from __future__ import annotations

import base64
import secrets
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from apps.api.app.chain.merkle import make_leaf, make_salted_hash
from apps.api.app.core.config import get_settings
from apps.api.app.core.database import get_db
from apps.api.app.core.deps import get_current_user
from apps.api.app.core.security import utcnow
from apps.api.app.ml.forgery import analyze_document_integrity
from apps.api.app.ml.ocr import run_ocr
from apps.api.app.models import Anchor, Appeal, Document, User
from apps.api.app.services.audit import log_access, log_audit, notify_user
from apps.api.app.storage.adapter import get_storage

router = APIRouter(prefix="/vault", tags=["vault"])


class AppealIn(BaseModel):
    reason: str


def _serialize_doc(d: Document, anchor: Optional[Anchor] = None) -> dict:
    return {
        "id": d.id,
        "title": d.title,
        "category": d.category,
        "mime_type": d.mime_type,
        "file_size_bytes": d.file_size_bytes,
        "salted_hash": d.salted_hash,
        "encryption_alg": d.encryption_alg,
        "iv_b64": d.iv_b64,
        "wrapped_dek_b64": d.wrapped_dek_b64,
        "ocr_fields": d.ocr_fields or {},
        "ocr_model_version": d.ocr_model_version,
        "forgery_score": d.forgery_score,
        "forgery_status": d.forgery_status,
        "forgery_reasons": d.forgery_reasons or [],
        "forgery_model_version": d.forgery_model_version,
        "review_status": d.review_status,
        "anchor_status": d.anchor_status,
        "client_record_id": d.client_record_id,
        "revoked": d.revoked,
        "created_at": d.created_at.isoformat() if d.created_at else None,
        "merkle_batch_id": anchor.merkle_batch_id if anchor else None,
    }


@router.get("/documents")
def list_documents(
    category: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Document).filter(Document.owner_id == user.id, Document.deleted_at.is_(None))
    if category and category != "all":
        q = q.filter(Document.category == category)
    total = q.count()
    docs = q.order_by(Document.created_at.desc()).offset(offset).limit(min(limit, 100)).all()
    anchors = {
        a.document_id: a
        for a in db.query(Anchor).filter(Anchor.document_id.in_([d.id for d in docs])).all()
    } if docs else {}
    return {
        "total": total,
        "items": [_serialize_doc(d, anchors.get(d.id)) for d in docs],
    }


@router.post("/documents")
async def upload_document(
    title: str = Form(...),
    category: str = Form("identity"),
    encryption_alg: str = Form("AES-GCM-256"),
    iv_b64: Optional[str] = Form(None),
    wrapped_dek_b64: Optional[str] = Form(None),
    client_record_id: Optional[str] = Form(None),
    hint_text: Optional[str] = Form(""),
    salted_hash_override: Optional[str] = Form(None),
    ciphertext: Optional[UploadFile] = File(None),
    preview_image: Optional[UploadFile] = File(None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    s = get_settings()
    if client_record_id:
        existing = (
            db.query(Document)
            .filter(Document.owner_id == user.id, Document.client_record_id == client_record_id)
            .first()
        )
        if existing:
            return _serialize_doc(existing)

    raw_bytes = await ciphertext.read() if ciphertext else b"placeholder-empty-ciphertext"
    if len(raw_bytes) > s.MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"File exceeds {s.MAX_UPLOAD_MB} MB limit.")

    preview_bytes = await preview_image.read() if preview_image else None
    filename = ciphertext.filename if ciphertext else title
    mime = ciphertext.content_type if ciphertext and ciphertext.content_type else "application/octet-stream"

    # Optional integrity pre-check on preview raster image (never stores plaintext image!)
    forgery = analyze_document_integrity(preview_bytes, filename=filename)
    ocr = run_ocr(
        filename=filename,
        hint_text=hint_text or "",
        image_bytes=preview_bytes,
        category=category,
        locale=user.locale,
    )

    doc_salt = secrets.token_hex(16)
    salted_hash = salted_hash_override or make_salted_hash(raw_bytes, doc_salt)
    if db.query(Document).filter(Document.salted_hash == salted_hash).first():
        doc_salt = secrets.token_hex(16)
        salted_hash = make_salted_hash(raw_bytes, doc_salt)

    storage_key = f"{user.id}/{secrets.token_hex(12)}.enc"
    get_storage().put_bytes(storage_key, raw_bytes, content_type="application/octet-stream")

    doc = Document(
        owner_id=user.id,
        title=title[:160],
        category=category[:40],
        mime_type=mime[:100],
        file_size_bytes=len(raw_bytes),
        salted_hash=salted_hash,
        doc_salt=doc_salt,
        storage_key=storage_key,
        encryption_alg=encryption_alg,
        iv_b64=iv_b64,
        wrapped_dek_b64=wrapped_dek_b64,
        ocr_fields=ocr.get("fields", {}),
        ocr_model_version=ocr.get("model_version"),
        forgery_score=forgery["score"],
        forgery_status=forgery["status"],
        forgery_reasons=forgery["reasons"],
        forgery_model_version=forgery["model_version"],
        review_status="needs_review" if forgery["needs_human_review"] else "approved",
        client_record_id=client_record_id,
        anchor_status="queued",
    )
    db.add(doc)
    db.flush()

    anchor = Anchor(
        document_id=doc.id,
        salted_hash=salted_hash,
        leaf_hash=make_leaf(salted_hash),
        status="queued",
    )
    db.add(anchor)
    user.usage_count += 1
    log_audit(
        db,
        action="vault.document_saved",
        entity_type="document",
        entity_id=doc.id,
        actor_id=user.id,
        model_version=forgery["model_version"],
        summary=f"Encrypted document saved (status={forgery['status']})",
    )
    if forgery["needs_human_review"]:
        notify_user(
            db,
            user_id=user.id,
            title="Check this document",
            body=f"'{doc.title}' was saved safely and flagged for quick human review. You can appeal anytime.",
        )
    db.commit()
    db.refresh(doc)
    return _serialize_doc(doc, anchor)


@router.get("/documents/{doc_id}")
def get_document(doc_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == doc_id, Document.owner_id == user.id, Document.deleted_at.is_(None)).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    anchor = db.query(Anchor).filter(Anchor.document_id == doc.id).first()
    log_access(db, resource_type="document", resource_id=doc.id, action="view_metadata", actor_id=user.id, owner_id=user.id)
    db.commit()
    return _serialize_doc(doc, anchor)


@router.get("/documents/{doc_id}/ciphertext")
def download_ciphertext(doc_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == doc_id, Document.owner_id == user.id, Document.deleted_at.is_(None)).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    blob = get_storage().get_bytes(doc.storage_key)
    if blob is None:
        raise HTTPException(status_code=404, detail="Ciphertext blob not found")
    log_access(db, resource_type="document", resource_id=doc.id, action="download_ciphertext", actor_id=user.id, owner_id=user.id)
    db.commit()
    return {
        "id": doc.id,
        "iv_b64": doc.iv_b64,
        "wrapped_dek_b64": doc.wrapped_dek_b64,
        "ciphertext_b64": base64.b64encode(blob).decode("ascii"),
    }


@router.delete("/documents/{doc_id}")
def delete_document(doc_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == doc_id, Document.owner_id == user.id, Document.deleted_at.is_(None)).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    get_storage().delete(doc.storage_key)
    doc.doc_salt = "erased"
    doc.deleted_at = utcnow()
    doc.revoked = True
    anchor = db.query(Anchor).filter(Anchor.document_id == doc.id).first()
    if anchor:
        anchor.revoked = True
        anchor.status = "revoked"
    log_audit(db, action="vault.document_erased", entity_type="document", entity_id=doc.id, actor_id=user.id, summary="Document ciphertext and salt erased (DPDP effective erasure)")
    db.commit()
    return {"status": "erased"}


@router.post("/documents/{doc_id}/appeal")
def appeal_document(doc_id: str, body: AppealIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == doc_id, Document.owner_id == user.id, Document.deleted_at.is_(None)).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    appeal = Appeal(document_id=doc.id, user_id=user.id, reason=body.reason[:1000], status="open")
    doc.review_status = "appealed"
    db.add(appeal)
    log_audit(db, action="vault.appeal_submitted", entity_type="document", entity_id=doc.id, actor_id=user.id, summary="User appealed automated integrity flag")
    db.commit()
    return {"id": appeal.id, "status": appeal.status}
