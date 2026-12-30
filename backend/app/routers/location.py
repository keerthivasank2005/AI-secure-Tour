"""M3 Router: Consent-gated location ingestion, geofencing, server-side check-ins, and retention."""

from datetime import datetime, timedelta, timezone
import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.ai_engine.geofence import compute_zone_transitions, find_containing_zones
from app.core.audit import record_audit_event
from app.core.security import get_current_user, require_role
from app.db.session import db

logger = logging.getLogger("ai_securetour.location")

router = APIRouter(prefix="/location", tags=["Location, Geofencing & Server-Side Check-Ins"])

DEFAULT_RETENTION_DAYS = 30
ALLOWED_CLIENT_CHECKIN_RESPONSES = {"CONFIRMED_SAFE", "NEED_HELP"}


class LocationIngestRequest(BaseModel):
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    accuracy_m: Optional[float] = Field(default=None, ge=0.0)
    speed_mps: Optional[float] = Field(default=None, ge=0.0)
    is_mock_reported: bool = False
    recorded_at: Optional[datetime] = None


class CheckinCreateRequest(BaseModel):
    due_in_seconds: int = Field(ge=10, le=86400)
    trigger_reason: str = Field(default="MANUAL", max_length=100)


class CheckinRespondRequest(BaseModel):
    response: str


class ConsentToggleRequest(BaseModel):
    exact_location_granted: bool


def _has_location_consent(user_id: str) -> bool:
    consent = db.map_get("location_consents", user_id)
    if consent is None:
        return True
    return bool(consent.get("exact_location_granted", False))


def _parse_dt(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, str):
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc)


def escalate_due_checkins(now: Optional[datetime] = None) -> List[Dict[str, Any]]:
    """Server-side escalation worker logic (Procrastinate task target).

    Escalates overdue PENDING check-ins even if the tourist's phone is offline or dead.
    """
    cutoff = now or datetime.now(timezone.utc)
    escalated: List[Dict[str, Any]] = []

    for record_key, checkin in db.records_with_keys("checkins"):
        if checkin.get("status") != "PENDING":
            continue
        due_at = _parse_dt(checkin.get("due_at"))
        if due_at <= cutoff:
            checkin["status"] = "ESCALATED"
            checkin["escalated_at"] = cutoff
            db.update_record("checkins", record_key, checkin)
            escalated.append(checkin)

            # Queue dry-run notification without any coordinates
            db.append(
                "notification_outbox",
                {
                    "id": db.next_id("notification"),
                    "channel": "FCM",
                    "event_type": "CHECKIN_ESCALATED",
                    "checkin_id": checkin["id"],
                    "status": "ESCALATED",
                    "delivery_state": "QUEUED_DRY_RUN",
                    "created_at": cutoff,
                },
            )
            logger.warning("Server-side check-in escalated: checkin_id=%s", checkin["id"])
    return escalated


def prune_expired_location_history(now: Optional[datetime] = None) -> int:
    """Delete raw location_history entries older than their expires_at timestamp."""
    cutoff = now or datetime.now(timezone.utc)
    removed = 0

    for record_key, history in db.records_with_keys("location_history"):
        if not isinstance(history, list):
            continue
        kept = [pt for pt in history if _parse_dt(pt.get("expires_at")) >= cutoff]
        diff = len(history) - len(kept)
        if diff > 0:
            removed += diff
            db.update_record("location_history", record_key, kept)
    return removed


@router.post("/consent")
async def set_location_consent(
    payload: ConsentToggleRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    user_id = current_user["sub"]
    record = {
        "user_id": user_id,
        "exact_location_granted": payload.exact_location_granted,
        "updated_at": datetime.now(timezone.utc),
    }
    db.map_set("location_consents", user_id, record)
    return record


@router.post("/ingest")
async def ingest_location(
    payload: LocationIngestRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    user_id = current_user["sub"]
    if not _has_location_consent(user_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Location sharing consent is revoked.",
        )

    now = payload.recorded_at or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    expires_at = now + timedelta(days=DEFAULT_RETENTION_DAYS)

    point = {
        "latitude": payload.latitude,
        "longitude": payload.longitude,
        "accuracy_m": payload.accuracy_m,
        "speed_mps": payload.speed_mps,
        "is_mock_reported": payload.is_mock_reported,
        "recorded_at": now,
        "expires_at": expires_at,
    }

    history = db.map_get("location_history", user_id, [])
    history.append(point)
    db.map_set("location_history", user_id, history)
    db.map_set("last_known_location", user_id, point)

    zones = db.records("risk_zones")
    matched = find_containing_zones(payload.latitude, payload.longitude, zones)
    current_zone_ids = {str(z.get("id", z.get("name"))) for z in matched}

    prev_state = db.map_get("user_zone_state", user_id, {"zone_ids": []})
    prev_zone_ids = set(prev_state.get("zone_ids", []))
    transitions = compute_zone_transitions(prev_zone_ids, matched)
    db.map_set("user_zone_state", user_id, {"zone_ids": sorted(current_zone_ids)})

    for event in transitions:
        db.append(
            "zone_events",
            {
                "id": db.next_id("zone_event"),
                "user_id": user_id,
                **event,
                "occurred_at": now,
            },
        )

    return {
        "stored": True,
        "retention_days": DEFAULT_RETENTION_DAYS,
        "expires_at": expires_at,
        "zone_events": transitions,
    }


@router.get("/last-known")
async def get_last_known_location(current_user: Dict[str, Any] = Depends(get_current_user)):
    user_id = current_user["sub"]
    point = db.map_get("last_known_location", user_id)
    if point is None:
        raise HTTPException(status_code=404, detail="No location recorded for this user.")
    return {"user_id": user_id, **point}


@router.get("/zone-events/mine")
async def list_my_zone_events(current_user: Dict[str, Any] = Depends(get_current_user)):
    user_id = current_user["sub"]
    return {
        "events": [
            e for e in reversed(db.records("zone_events")) if e.get("user_id") == user_id
        ]
    }


@router.post("/checkins", status_code=status.HTTP_201_CREATED)
async def create_checkin(
    payload: CheckinCreateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    user_id = current_user["sub"]
    now = datetime.now(timezone.utc)
    due_at = now + timedelta(seconds=payload.due_in_seconds)
    checkin_id = db.next_id("checkin")

    record = {
        "id": checkin_id,
        "user_id": user_id,
        "trigger_reason": payload.trigger_reason,
        "status": "PENDING",
        "due_at": due_at,
        "responded_at": None,
        "escalated_at": None,
        "created_at": now,
    }
    db.update_record("checkins", f"item:{checkin_id}", record)
    return record


@router.get("/checkins/mine")
async def list_my_checkins(current_user: Dict[str, Any] = Depends(get_current_user)):
    user_id = current_user["sub"]
    return {
        "checkins": [
            c for c in reversed(db.records("checkins")) if c.get("user_id") == user_id
        ]
    }


@router.post("/checkins/{checkin_id}/respond")
async def respond_to_checkin(
    checkin_id: int,
    payload: CheckinRespondRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    response_value = payload.response.strip().upper()
    if response_value not in ALLOWED_CLIENT_CHECKIN_RESPONSES:
        raise HTTPException(
            status_code=422,
            detail="Invalid check-in response. Only CONFIRMED_SAFE or NEED_HELP are allowed.",
        )

    for record_key, checkin in db.records_with_keys("checkins"):
        if checkin.get("id") == checkin_id:
            if checkin.get("user_id") != current_user["sub"]:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You do not have permission to respond to this check-in.",
                )
            if checkin.get("status") != "PENDING":
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Check-in is already {checkin.get('status')}.",
                )
            checkin["status"] = response_value
            checkin["responded_at"] = datetime.now(timezone.utc)
            db.update_record("checkins", record_key, checkin)
            return checkin
    raise HTTPException(status_code=404, detail="Check-in not found.")


@router.post("/checkins/process-due")
async def process_due_checkins(
    operator: Dict[str, Any] = Depends(require_role(["OPERATOR", "ADMIN"])),
):
    escalated = escalate_due_checkins()
    record_audit_event(
        actor=operator,
        action="PROCESS_DUE_CHECKINS",
        target_table="checkins",
        reason=f"Escalated {len(escalated)} overdue check-in(s)",
    )
    return {"escalated_count": len(escalated), "escalated_ids": [c["id"] for c in escalated]}


@router.post("/retention/prune")
async def run_location_retention_prune(
    admin: Dict[str, Any] = Depends(require_role(["ADMIN"])),
):
    removed = prune_expired_location_history()
    record_audit_event(
        actor=admin,
        action="PRUNE_LOCATION_HISTORY",
        target_table="location_history",
        reason=f"Removed {removed} expired location point(s)",
    )
    return {"removed_count": removed}
