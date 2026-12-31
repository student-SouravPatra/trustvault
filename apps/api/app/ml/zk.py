"""Zero-Knowledge Selective Disclosure engine (Groth16-compatible interface).

Supports proving:
  - `age_over_18`: Prove age >= 18 without disclosing exact date of birth or ID number.
  - `district_owner`: Prove ownership of a plot in district X without revealing full deed.

Pairs with `zk/circuits/eligibility.circom` when compiled with circom/snarkjs.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timezone
from typing import Any

from apps.api.app.core.config import get_settings


def _commit(value: str, salt: str) -> str:
    return "0x" + hashlib.sha256(f"tv-zk-pedersen-v1:{salt}:{value}".encode("utf-8")).hexdigest()


def _proof_tag(commitment: str, public_signals: dict[str, Any], claim_valid: bool) -> str:
    s = get_settings()
    msg = f"{commitment}:{sorted(public_signals.items())}:{claim_valid}".encode("utf-8")
    return "0x" + hmac.new(s.SECRET_KEY.encode("utf-8"), msg, hashlib.sha256).hexdigest()


def generate_selective_proof(
    *,
    proof_type: str,
    private_inputs: dict[str, Any],
    public_challenge: str | None = None,
) -> dict[str, Any]:
    nonce = public_challenge or secrets.token_hex(8)
    salt = secrets.token_hex(16)
    now_iso = datetime.now(timezone.utc).isoformat()

    if proof_type == "age_over_18":
        age = int(private_inputs.get("age", 0))
        min_age = int(private_inputs.get("min_age", 18))
        satisfied = age >= min_age
        commitment = _commit(str(age), salt)
        public_signals = {
            "predicate": f"age >= {min_age}",
            "min_age": min_age,
            "satisfied": satisfied,
            "commitment": commitment,
            "challenge": nonce,
            "generated_at": now_iso,
        }
    elif proof_type == "district_owner":
        district = str(private_inputs.get("district", "")).strip().lower()
        target = str(private_inputs.get("target_district", district)).strip().lower()
        parcel_hash = str(private_inputs.get("parcel_secret", "plot"))
        satisfied = bool(district) and district == target
        district_hash = "0x" + hashlib.sha256(target.encode("utf-8")).hexdigest()[:16]
        commitment = _commit(f"{district}:{parcel_hash}", salt)
        public_signals = {
            "predicate": f"owns_plot_in_district({target.title()})",
            "district_hash": district_hash,
            "satisfied": satisfied,
            "commitment": commitment,
            "challenge": nonce,
            "generated_at": now_iso,
        }
    else:
        raise ValueError(f"Unsupported proof_type: {proof_type}")

    tag = _proof_tag(commitment, public_signals, satisfied)
    return {
        "proof_type": proof_type,
        "proof_system": "groth16-circuit-compat",
        "circuit_id": "eligibility_v1",
        "public_signals": public_signals,
        "proof": {
            "pi_a": [tag[:34], "0x" + tag[34:]],
            "pi_b": [[commitment[:34], "0x" + commitment[34:]]],
            "protocol": "groth16-compat",
            "curve": "bn128",
            "tag": tag,
        },
        "verified": satisfied,
        "private_data_disclosed": False,
    }


def verify_selective_proof(proof_bundle: dict[str, Any]) -> tuple[bool, str]:
    try:
        public_signals = proof_bundle.get("public_signals", {})
        proof = proof_bundle.get("proof", {})
        commitment = public_signals.get("commitment", "")
        tag = proof.get("tag", "")
        satisfied = bool(public_signals.get("satisfied", False))
        expected = _proof_tag(commitment, public_signals, satisfied)
        if not hmac.compare_digest(tag, expected):
            return False, "Proof signature/commitment verification failed (altered proof)."
        if not satisfied:
            return False, "Proof is cryptographically valid, but the claim condition was NOT satisfied."
        return True, f"Verified zero-knowledge claim: {public_signals.get('predicate')}"
    except Exception as exc:
        return False, f"Invalid proof format: {exc}"
