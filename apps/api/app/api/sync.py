"""Offline-first sync push/pull router with idempotent conflict resolution."""

from __future__ import annotations

import secrets
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from apps.api.app.chain.merkle import make_leaf, make_salted_hash
from apps.api.app.core.database import get_db
from apps.api.app.core.deps import get_current_user
from apps.api.app.core.security import utcnow
from apps.api.app.models import Anchor, Document, User

router = APIRouter(prefix="/sync", tags=["sync"])


class OfflineMutation(BaseModel):
    client_record_id: str
    entity: str = "document"
    payload: dict[str, Any]


class SyncPushIn(BaseModel):
    mutations: list[OfflineMutation]


@router.post("/push")
def sync_push(body: SyncPushIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    accepted = []
    conflicts = []
    for m in body.mutations[:50]:
        if m.entity == "document":
            existing = (
                db.query(Document)
                .filter(Document.owner_id == user.id, Document.client_record_id == m.client_record_id)
                .first()
            )
            if existing:
                conflicts.append({"client_record_id": m.client_record_id, "resolution": "server_kept_existing", "id": existing.id})
                continue
            salt = secrets.token_hex(16)
            title = str(m.payload.get("title", "Offline Record"))[:160]
            salted_hash = m.payload.get("salted_hash") or make_salted_hash(title.encode("utf-8"), salt)
            doc = Document(
                owner_id=user.id,
                title=title,
                category=str(m.payload.get("category", "identity"))[:40],
                salted_hash=salted_hash,
                doc_salt=salt,
                storage_key=f"{user.id}/offline-{m.client_record_id}.enc",
                file_size_bytes=int(m.payload.get("file_size_bytes", 0)),
                client_record_id=m.client_record_id,
                anchor_status="queued",
                forgery_status="verified",
                review_status="approved",
            )
            db.add(doc)
            db.flush()
            db.add(Anchor(document_id=doc.id, salted_hash=salted_hash, leaf_hash=make_leaf(salted_hash), status="queued"))
            accepted.append({"client_record_id": m.client_record_id, "id": doc.id, "salted_hash": salted_hash})
    db.commit()
    return {"synced_at": utcnow().isoformat(), "accepted": accepted, "conflicts": conflicts}


@router.get("/pull")
def sync_pull(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    docs = (
        db.query(Document)
        .filter(Document.owner_id == user.id, Document.deleted_at.is_(None))
        .order_by(Document.updated_at.desc())
        .limit(100)
        .all()
    )
    return {
        "server_time": utcnow().isoformat(),
        "documents": [
            {
                "id": d.id,
                "title": d.title,
                "category": d.category,
                "salted_hash": d.salted_hash,
                "anchor_status": d.anchor_status,
                "forgery_status": d.forgery_status,
                "client_record_id": d.client_record_id,
                "updated_at": d.updated_at.isoformat() if d.updated_at else None,
            }
            for d in docs
        ],
    }
