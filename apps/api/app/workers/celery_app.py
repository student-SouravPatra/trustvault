"""Celery background worker for Merkle batch anchoring and async tasks."""

from __future__ import annotations

from celery import Celery

from apps.api.app.core.config import get_settings
from apps.api.app.core.database import SessionLocal

settings = get_settings()

celery_app = Celery(
    "trustvault",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="Asia/Kolkata",
    enable_utc=True,
    beat_schedule={
        "batch-anchor-every-5-mins": {
            "task": "trustvault.anchor_queued_documents",
            "schedule": 300.0,
        }
    },
)


@celery_app.task(name="trustvault.anchor_queued_documents")
def anchor_queued_documents() -> dict:
    from apps.api.app.api.anchor import run_merkle_batch

    db = SessionLocal()
    try:
        return run_merkle_batch(db)
    finally:
        db.close()
