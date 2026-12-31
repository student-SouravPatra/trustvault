import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import jwt

from apps.api.app.core.config import get_settings

ROLES = ("user", "family_member", "notary", "issuer", "verifier", "ngo_admin", "admin")
MODES = ("beginner", "intermediate", "pro")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def hash_value(value: str, salt: Optional[str] = None) -> str:
    """SHA-256 hash with optional salt (used for OTPs, refresh tokens, API keys, IP hashes)."""
    s = get_settings()
    pepper = salt if salt is not None else s.SECRET_KEY[:16]
    return hashlib.sha256(f"{pepper}:{value}".encode("utf-8")).hexdigest()


def verify_hash(value: str, expected_hash: str, salt: Optional[str] = None) -> bool:
    return hmac.compare_digest(hash_value(value, salt=salt), expected_hash)


def hash_password_like(secret: str) -> str:
    """PBKDF2-HMAC-SHA256 for any secret string (portable across environments)."""
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", secret.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"pbkdf2_sha256$120000${salt}${dk.hex()}"


def verify_password_like(secret: str, stored: str) -> bool:
    try:
        _, iters_str, salt, expected_hex = stored.split("$")
        dk = hashlib.pbkdf2_hmac(
            "sha256", secret.encode("utf-8"), salt.encode("utf-8"), int(iters_str)
        )
        return hmac.compare_digest(dk.hex(), expected_hex)
    except Exception:
        return False


def create_access_token(subject: str, role: str, mode: str, extra: Optional[dict[str, Any]] = None) -> str:
    s = get_settings()
    now = utcnow()
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "mode": mode,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=s.ACCESS_TOKEN_EXPIRE_MINUTES)).timestamp()),
        "jti": secrets.token_hex(8),
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, s.SECRET_KEY, algorithm=s.JWT_ALGORITHM)


def create_refresh_token() -> tuple[str, str, datetime]:
    s = get_settings()
    raw = secrets.token_urlsafe(48)
    expires = utcnow() + timedelta(days=s.REFRESH_TOKEN_EXPIRE_DAYS)
    return raw, hash_value(raw), expires


def decode_token(token: str) -> dict[str, Any]:
    s = get_settings()
    return jwt.decode(token, s.SECRET_KEY, algorithms=[s.JWT_ALGORITHM])


def derive_smart_account_address(user_id: str) -> str:
    """Deterministic counterfactual ERC-4337-style smart account address derived from user ID."""
    digest = hashlib.sha256(f"trustvault-smart-account-v1:{user_id}".encode("utf-8")).hexdigest()
    return "0x" + digest[:40]


def generate_api_key() -> tuple[str, str, str]:
    """Return (raw_key, key_prefix, key_hash)."""
    raw = f"tv_live_{secrets.token_urlsafe(28)}"
    prefix = raw[:14]
    return raw, prefix, hash_value(raw)
