from collections.abc import Callable
from typing import Optional

import jwt
from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from apps.api.app.core.database import get_db
from apps.api.app.core.security import decode_token, hash_value
from apps.api.app.models import ApiKey, Institution, User


def _extract_bearer(authorization: Optional[str], request: Request) -> Optional[str]:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization.split(" ", 1)[1].strip()
    cookie_token = request.cookies.get("tv_access_token")
    return cookie_token


def get_current_user(
    request: Request,
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    token = _extract_bearer(authorization, request)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please sign in.",
        )
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")
        user_id = payload.get("sub")
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(status_code=401, detail="Session expired. Please refresh or sign in.") from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status_code=401, detail="Invalid authentication token.") from exc

    user = db.query(User).filter(User.id == user_id, User.is_deleted.is_(False)).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Account not found or inactive.")
    return user


def get_optional_user(
    request: Request,
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> Optional[User]:
    token = _extract_bearer(authorization, request)
    if not token:
        return None
    try:
        payload = decode_token(token)
        user_id = payload.get("sub")
        return db.query(User).filter(User.id == user_id, User.is_deleted.is_(False)).first()
    except Exception:
        return None


def require_roles(*allowed_roles: str) -> Callable:
    def _checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_roles and user.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires one of roles: {', '.join(allowed_roles)}",
            )
        return user

    return _checker


def get_institution_from_api_key(
    x_api_key: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> Optional[Institution]:
    if not x_api_key:
        return None
    key_hash = hash_value(x_api_key)
    api_key = (
        db.query(ApiKey).filter(ApiKey.key_hash == key_hash, ApiKey.revoked_at.is_(None)).first()
    )
    if not api_key:
        raise HTTPException(status_code=401, detail="Invalid or revoked API key.")
    return db.query(Institution).filter(Institution.id == api_key.institution_id).first()
