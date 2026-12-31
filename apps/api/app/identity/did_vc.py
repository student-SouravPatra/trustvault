"""W3C DID (did:key Ed25519) and Verifiable Credentials (VC) signer & verifier."""

from __future__ import annotations

import base64
import hashlib
import json
from datetime import datetime, timedelta, timezone
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

_BASE58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def b58encode(data: bytes) -> str:
    n = int.from_bytes(data, "big")
    out = ""
    while n > 0:
        n, rem = divmod(n, 58)
        out = _BASE58_ALPHABET[rem] + out
    pad = 0
    for b in data:
        if b == 0:
            pad += 1
        else:
            break
    return "1" * pad + out


def b58decode(text: str) -> bytes:
    n = 0
    for ch in text:
        n = n * 58 + _BASE58_ALPHABET.index(ch)
    out = n.to_bytes((n.bit_length() + 7) // 8, "big") if n > 0 else b""
    pad = len(text) - len(text.lstrip("1"))
    return b"\x00" * pad + out


def generate_did_key() -> tuple[str, str, str]:
    """Generate an Ed25519 did:key. Returns (did, private_key_pem, public_key_pem)."""
    priv = Ed25519PrivateKey.generate()
    pub = priv.public_key()
    raw_pub = pub.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    # Multicodec prefix for ed25519-pub is 0xed01
    did = "did:key:z" + b58encode(b"\xed\x01" + raw_pub)
    priv_pem = priv.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode("utf-8")
    pub_pem = pub.public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")
    return did, priv_pem, pub_pem


def public_key_from_did(did: str) -> Ed25519PublicKey:
    if not did.startswith("did:key:z"):
        raise ValueError("Unsupported DID method; expected did:key:z...")
    decoded = b58decode(did[len("did:key:z") :])
    if len(decoded) != 34 or decoded[:2] != b"\xed\x01":
        raise ValueError("Invalid Ed25519 multicodec did:key")
    return Ed25519PublicKey.from_public_bytes(decoded[2:])


def canonical_json(obj: dict[str, Any]) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")


def issue_verifiable_credential(
    *,
    issuer_did: str,
    issuer_name: str,
    issuer_private_key_pem: str,
    holder_did: str,
    credential_type: str,
    claims: dict[str, Any],
    valid_days: int = 365,
) -> tuple[dict[str, Any], str]:
    """Issue a signed W3C Verifiable Credential. Returns (vc_json, vc_hash_hex)."""
    now = datetime.now(timezone.utc)
    exp = now + timedelta(days=valid_days)

    payload: dict[str, Any] = {
        "@context": [
            "https://www.w3.org/2018/credentials/v1",
            "https://trustvault.example/contexts/v1",
        ],
        "id": f"urn:uuid:{hashlib.sha256((issuer_did + holder_did + now.isoformat()).encode()).hexdigest()[:24]}",
        "type": ["VerifiableCredential", f"{credential_type}Credential"],
        "issuer": {"id": issuer_did, "name": issuer_name},
        "issuanceDate": now.isoformat(),
        "expirationDate": exp.isoformat(),
        "credentialSubject": {
            "id": holder_did,
            **claims,
        },
    }

    priv = serialization.load_pem_private_key(issuer_private_key_pem.encode("utf-8"), password=None)
    assert isinstance(priv, Ed25519PrivateKey)
    sig_bytes = priv.sign(canonical_json(payload))
    sig_b64 = base64.urlsafe_b64encode(sig_bytes).decode("ascii").rstrip("=")

    vc = {
        **payload,
        "proof": {
            "type": "Ed25519Signature2020",
            "created": now.isoformat(),
            "verificationMethod": f"{issuer_did}#key-1",
            "proofPurpose": "assertionMethod",
            "proofValue": sig_b64,
        },
    }
    vc_hash = "0x" + hashlib.sha256(canonical_json(vc)).hexdigest()
    return vc, vc_hash


def verify_verifiable_credential(vc: dict[str, Any]) -> tuple[bool, str]:
    """Verify cryptographic signature and expiration of a W3C VC."""
    try:
        proof = vc.get("proof")
        if not proof or "proofValue" not in proof:
            return False, "Missing cryptographic proof"
        issuer_field = vc.get("issuer", {})
        issuer_did = issuer_field.get("id") if isinstance(issuer_field, dict) else str(issuer_field)
        pub = public_key_from_did(issuer_did)

        unsigned = {k: v for k, v in vc.items() if k != "proof"}
        sig_b64 = proof["proofValue"]
        padded = sig_b64 + "=" * (-len(sig_b64) % 4)
        sig_bytes = base64.urlsafe_b64decode(padded.encode("ascii"))
        pub.verify(sig_bytes, canonical_json(unsigned))

        exp_str = vc.get("expirationDate")
        if exp_str:
            exp = datetime.fromisoformat(exp_str.replace("Z", "+00:00"))
            if datetime.now(timezone.utc) > exp:
                return False, "Credential has expired"

        return True, "Signature verified against issuer DID"
    except InvalidSignature:
        return False, "Invalid issuer signature (credential may be altered)"
    except Exception as exc:
        return False, f"Verification failed: {exc}"
