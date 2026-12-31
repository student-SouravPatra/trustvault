"""Merkle batching & blockchain anchoring router."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from apps.api.app.chain.adapter import get_chain_adapter
from apps.api.app.chain.merkle import build_merkle_tree
from apps.api.app.core.database import get_db
from apps.api.app.core.deps import get_current_user
from apps.api.app.core.security import utcnow
from apps.api.app.models import Anchor, Document, MerkleBatch, User
from apps.api.app.services.audit import log_audit, notify_user

router = APIRouter(prefix="/anchor", tags=["anchor"])


def run_merkle_batch(db: Session, actor_id: str | None = None) -> dict:
    queued = db.query(Anchor).filter(Anchor.status == "queued", Anchor.revoked.is_(False)).all()
    if not queued:
        return {"status": "no_queued_documents", "anchored_count": 0}

    leaves = [a.leaf_hash for a in queued]
    tree = build_merkle_tree(leaves)
    adapter = get_chain_adapter()
    receipt = adapter.anchor_merkle_root(tree.root, len(leaves))

    batch = MerkleBatch(
        merkle_root=tree.root,
        leaf_count=len(leaves),
        chain_name=receipt.chain_name,
        chain_id=receipt.chain_id,
        contract_batch_id=receipt.contract_batch_id,
        contract_address=receipt.contract_address,
        tx_hash=receipt.tx_hash,
        block_number=receipt.block_number,
        status="anchored",
        anchored_at=utcnow(),
    )
    db.add(batch)
    db.flush()

    owner_ids: set[str] = set()
    for idx, anchor in enumerate(queued):
        anchor.merkle_batch_id = batch.id
        anchor.leaf_index = idx
        anchor.merkle_proof = tree.proofs.get(anchor.leaf_hash, [])
        anchor.status = "anchored"
        doc = db.query(Document).filter(Document.id == anchor.document_id).first()
        if doc:
            doc.anchor_status = "anchored"
            owner_ids.add(doc.owner_id)

    for oid in owner_ids:
        notify_user(
            db,
            user_id=oid,
            title="Records anchored on chain",
            body="Your saved records are now sealed in a tamper-proof batch.",
        )

    log_audit(
        db,
        action="anchor.batch_anchored",
        entity_type="merkle_batch",
        entity_id=batch.id,
        actor_id=actor_id,
        summary=f"Anchored {len(leaves)} leaves on {receipt.chain_name} ({receipt.mode})",
        extra={"tx_hash": receipt.tx_hash, "mode": receipt.mode},
    )
    db.commit()
    return {
        "batch_id": batch.id,
        "merkle_root": batch.merkle_root,
        "leaf_count": batch.leaf_count,
        "tx_hash": batch.tx_hash,
        "block_number": batch.block_number,
        "chain_name": batch.chain_name,
        "mode": receipt.mode,
        "anchored_count": len(leaves),
    }


@router.post("/batch")
def trigger_batch(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return run_merkle_batch(db, actor_id=user.id)


@router.get("/network")
def network_status():
    return get_chain_adapter().network_status()


@router.get("/batches")
def list_batches(db: Session = Depends(get_db)):
    rows = db.query(MerkleBatch).order_by(MerkleBatch.created_at.desc()).limit(50).all()
    return [
        {
            "id": b.id,
            "merkle_root": b.merkle_root,
            "leaf_count": b.leaf_count,
            "chain_name": b.chain_name,
            "chain_id": b.chain_id,
            "contract_batch_id": b.contract_batch_id,
            "tx_hash": b.tx_hash,
            "block_number": b.block_number,
            "status": b.status,
            "anchored_at": b.anchored_at.isoformat() if b.anchored_at else None,
        }
        for b in rows
    ]


@router.get("/proof/{document_id}")
def get_merkle_proof(document_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id, Document.owner_id == user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    anchor = db.query(Anchor).filter(Anchor.document_id == doc.id).first()
    if not anchor:
        raise HTTPException(status_code=404, detail="Anchor record not found")
    batch = (
        db.query(MerkleBatch).filter(MerkleBatch.id == anchor.merkle_batch_id).first()
        if anchor.merkle_batch_id
        else None
    )
    return {
        "document_id": doc.id,
        "salted_hash": anchor.salted_hash,
        "leaf_hash": anchor.leaf_hash,
        "merkle_proof": anchor.merkle_proof or [],
        "status": anchor.status,
        "batch": {
            "merkle_root": batch.merkle_root,
            "tx_hash": batch.tx_hash,
            "block_number": batch.block_number,
            "chain_name": batch.chain_name,
        }
        if batch
        else None,
    }
