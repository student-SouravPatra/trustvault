from typing import Optional

from sqlalchemy.orm import Session

from apps.api.app.core.logging import redact_pii
from apps.api.app.core.security import hash_value
from apps.api.app.models import AccessLog, AuditLog, Notification


def log_audit(
    db: Session,
    *,
    action: str,
    entity_type: str,
    summary: str,
    actor_id: Optional[str] = None,
    entity_id: Optional[str] = None,
    model_version: Optional[str] = None,
    extra: Optional[dict] = None,
) -> AuditLog:
    entry = AuditLog(
        actor_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        summary=redact_pii(summary),
        model_version=model_version,
        extra=extra or {},
    )
    db.add(entry)
    return entry


def log_access(
    db: Session,
    *,
    resource_type: str,
    resource_id: str,
    action: str,
    actor_id: Optional[str] = None,
    owner_id: Optional[str] = None,
    client_ip: Optional[str] = None,
) -> AccessLog:
    entry = AccessLog(
        actor_id=actor_id,
        owner_id=owner_id,
        resource_type=resource_type,
        resource_id=resource_id,
        action=action,
        ip_hash=hash_value(client_ip) if client_ip else None,
    )
    db.add(entry)
    return entry


def notify_user(
    db: Session,
    *,
    user_id: str,
    title: str,
    body: str,
    channel: str = "in_app",
) -> Notification:
    n = Notification(
        user_id=user_id,
        channel=channel,
        title=redact_pii(title),
        body=redact_pii(body),
        status="sent",
    )
    db.add(n)
    return n
