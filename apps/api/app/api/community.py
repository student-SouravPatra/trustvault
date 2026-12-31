"""P2 Community features: land parcels, scam-alert feed, nominees & notifications."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from apps.api.app.core.database import get_db
from apps.api.app.core.deps import get_current_user
from apps.api.app.core.security import utcnow
from apps.api.app.models import LandParcel, Nominee, Notification, ScamAlert, User

router = APIRouter(prefix="/community", tags=["community"])


class LandParcelIn(BaseModel):
    parcel_code: str
    district: str
    state: str = "Maharashtra"
    area_sqft: float = 1200.0
    latitude: float = 18.5204
    longitude: float = 73.8567


class ScamAlertIn(BaseModel):
    title: str
    category: str = "phishing"
    severity: str = "high"
    district: str = "All India"
    description: str


class NomineeIn(BaseModel):
    nominee_name: str
    relationship: str
    contact: str
    release_condition: str = "Verified inactivity + 2 trusted contacts"


@router.get("/land-parcels")
def list_land_parcels(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(LandParcel).filter(LandParcel.owner_id == user.id).all()
    return [
        {
            "id": p.id,
            "parcel_code": p.parcel_code,
            "district": p.district,
            "state": p.state,
            "area_sqft": p.area_sqft,
            "latitude": p.latitude,
            "longitude": p.longitude,
            "ownership_history": p.ownership_history or [],
        }
        for p in rows
    ]


@router.post("/land-parcels")
def add_land_parcel(body: LandParcelIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = LandParcel(
        owner_id=user.id,
        parcel_code=body.parcel_code[:60],
        district=body.district[:80],
        state=body.state[:80],
        area_sqft=body.area_sqft,
        latitude=body.latitude,
        longitude=body.longitude,
        ownership_history=[{"year": utcnow().year, "owner": user.display_name, "event": "Anchored in TrustVault"}],
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return {"id": p.id, "parcel_code": p.parcel_code, "district": p.district}


@router.get("/scam-alerts")
def list_scam_alerts(db: Session = Depends(get_db)):
    rows = db.query(ScamAlert).order_by(ScamAlert.created_at.desc()).limit(50).all()
    return [
        {
            "id": s.id,
            "title": s.title,
            "category": s.category,
            "severity": s.severity,
            "district": s.district,
            "description": s.description,
            "upvotes": s.upvotes,
            "created_at": s.created_at.isoformat() if s.created_at else None,
        }
        for s in rows
    ]


@router.post("/scam-alerts")
def post_scam_alert(body: ScamAlertIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    s = ScamAlert(
        reporter_id=user.id,
        title=body.title[:180],
        category=body.category,
        severity=body.severity,
        district=body.district[:80],
        description=body.description[:1000],
    )
    db.add(s)
    db.commit()
    db.refresh(s)
    return {"id": s.id, "title": s.title}


@router.get("/nominees")
def list_nominees(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Nominee).filter(Nominee.user_id == user.id).all()
    return [
        {
            "id": n.id,
            "nominee_name": n.nominee_name,
            "relationship": n.relationship,
            "contact_masked": n.contact_masked,
            "release_condition": n.release_condition,
            "status": n.status,
        }
        for n in rows
    ]


@router.post("/nominees")
def add_nominee(body: NomineeIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = body.contact.strip()
    masked = c[:3] + "****" + c[-3:] if len(c) > 6 else "***"
    n = Nominee(
        user_id=user.id,
        nominee_name=body.nominee_name[:120],
        relationship=body.relationship[:40],
        contact_masked=masked,
        release_condition=body.release_condition[:160],
    )
    db.add(n)
    db.commit()
    db.refresh(n)
    return {"id": n.id, "nominee_name": n.nominee_name}


@router.delete("/nominees/{nominee_id}")
def delete_nominee(nominee_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.query(Nominee).filter(Nominee.id == nominee_id, Nominee.user_id == user.id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Nominee not found")
    db.delete(n)
    db.commit()
    return {"status": "deleted"}


@router.get("/notifications")
def list_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Notification)
        .filter(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc())
        .limit(40)
        .all()
    )
    return [
        {
            "id": n.id,
            "channel": n.channel,
            "title": n.title,
            "body": n.body,
            "status": n.status,
            "read": n.read_at is not None,
            "created_at": n.created_at.isoformat() if n.created_at else None,
        }
        for n in rows
    ]


@router.post("/notifications/{notif_id}/read")
def mark_read(notif_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.query(Notification).filter(Notification.id == notif_id, Notification.user_id == user.id).first()
    if n:
        n.read_at = utcnow()
        db.commit()
    return {"status": "read"}
