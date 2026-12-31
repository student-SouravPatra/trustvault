"""Zero-knowledge selective disclosure proof router."""

from __future__ import annotations

import secrets
from typing import Any, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from apps.api.app.core.database import get_db
from apps.api.app.core.deps import get_current_user
from apps.api.app.ml.zk import generate_selective_proof, verify_selective_proof
from apps.api.app.models import Proof, User

router = APIRouter(prefix="/zk", tags=["zk-privacy"])


class ProofGenerateIn(BaseModel):
    proof_type: str = "age_over_18"  # age_over_18 | district_owner
    private_inputs: dict[str, Any]
    document_id: Optional[str] = None
    public_challenge: Optional[str] = None


class ProofVerifyIn(BaseModel):
    proof_bundle: dict[str, Any]


@router.get("/circuit")
def circuit_info():
    return {
        "circuit_id": "eligibility_v1",
        "source": "zk/circuits/eligibility.circom",
        "supported_predicates": [
            {"id": "age_over_18", "label": "Prove Age >= 18", "discloses": "Nothing except yes/no eligibility"},
            {"id": "district_owner", "label": "Prove Plot Ownership in District", "discloses": "District match only, hides deed details"},
        ],
        "protocol": "groth16-circuit-compat",
    }


@router.get("/proofs")
def list_proofs(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Proof).filter(Proof.user_id == user.id).order_by(Proof.created_at.desc()).all()
    return [
        {
            "id": p.id,
            "proof_type": p.proof_type,
            "proof_system": p.proof_system,
            "public_signals": p.public_signals,
            "proof": p.proof_payload,
            "verified": p.verified,
            "share_code": p.share_code,
            "created_at": p.created_at.isoformat() if p.created_at else None,
        }
        for p in rows
    ]


@router.post("/proofs")
def create_proof(body: ProofGenerateIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    bundle = generate_selective_proof(
        proof_type=body.proof_type,
        private_inputs=body.private_inputs,
        public_challenge=body.public_challenge,
    )
    share_code = secrets.token_hex(6).upper()
    row = Proof(
        user_id=user.id,
        document_id=body.document_id,
        proof_type=bundle["proof_type"],
        proof_system=bundle["proof_system"],
        public_signals=bundle["public_signals"],
        proof_payload=bundle["proof"],
        verified=bundle["verified"],
        share_code=share_code,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {
        "id": row.id,
        "share_code": share_code,
        **bundle,
    }


@router.post("/verify")
def verify_proof(body: ProofVerifyIn):
    ok, message = verify_selective_proof(body.proof_bundle)
    return {"valid": ok, "message": message}
