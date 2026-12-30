"""Server-bound tools for the M6 Safety Agent.

Every tool is strictly bound to the authenticated `user_id` from the verified
auth token — never from user text or LLM output.
"""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

from app.db.session import db
from app.routers.emergency import NEARBY_EMERGENCY_SERVICES

AGENT_TOOL_NAMES = (
    "get_current_location",
    "get_safety_risk",
    "get_security_status",
    "get_nearby_services",
    "create_checkin",
    "create_emergency",
    "notify_operator",
)


def get_current_location(user_id: str) -> Dict[str, Any]:
    point = db.map_get("last_known_location", user_id)
    if not point:
        return {"available": False, "message": "No recorded location for this user."}
    return {
        "available": True,
        "latitude": point.get("latitude"),
        "longitude": point.get("longitude"),
        "recorded_at": str(point.get("recorded_at")),
    }


def get_safety_risk(user_id: str) -> Dict[str, Any]:
    score = db.map_get("risk_scores", user_id)
    if not score:
        return {"available": False, "message": "No safety risk score recorded yet."}
    return {
        "available": True,
        "safety_risk": score.get("safety_risk"),
        "level": score.get("level"),
        "zone_name": score.get("zone_name"),
    }


def get_security_status(user_id: str) -> Dict[str, Any]:
    events = [e for e in db.records("security_events") if e.get("user_id") == user_id]
    return {"user_event_count": len(events)}


def get_nearby_services(_user_id: str) -> Dict[str, List[Dict[str, Any]]]:
    return {"services": NEARBY_EMERGENCY_SERVICES}


def create_checkin(user_id: str, due_in_seconds: int = 300) -> Dict[str, Any]:
    now = datetime.now(timezone.utc)
    checkin_id = db.next_id("checkin")
    record = {
        "id": checkin_id,
        "user_id": user_id,
        "trigger_reason": "AGENT_REQUEST",
        "status": "PENDING",
        "due_at": now + timedelta(seconds=due_in_seconds),
        "responded_at": None,
        "escalated_at": None,
        "created_at": now,
    }
    db.update_record("checkins", f"item:{checkin_id}", record)
    return {"checkin_id": checkin_id, "status": "PENDING", "due_in_seconds": due_in_seconds}


def create_emergency(user_id: str, is_demo: bool = True) -> Dict[str, Any]:
    """Executed ONLY after explicit user confirmation interrupt."""
    now = datetime.now(timezone.utc)
    emergency_id = db.next_id("emergency")
    point = db.map_get("last_known_location", user_id) or {"latitude": 0.0, "longitude": 0.0}
    record = {
        "id": emergency_id,
        "user_id": user_id,
        "tourist_name": "Tourist",
        "emergency_type": "unspecified",
        "latitude": point.get("latitude", 0.0),
        "longitude": point.get("longitude", 0.0),
        "status": "NEW",
        "is_demo": is_demo,
        "safety_risk": None,
        "security_risk": None,
        "emergency_trust_score": None,
        "trust_level": "PENDING",
        "shap_factors": [],
        "created_at": now,
        "updated_at": now,
    }
    db.update_record("emergencies", f"item:{emergency_id}", record)
    return {"emergency_id": emergency_id, "status": "NEW", "is_demo": is_demo}


def notify_operator(user_id: str, note: str = "User requested operator assistance") -> Dict[str, Any]:
    """Executed ONLY after explicit user confirmation interrupt."""
    now = datetime.now(timezone.utc)
    notif_id = db.next_id("notification")
    record = {
        "id": notif_id,
        "channel": "OPERATOR_QUEUE",
        "event_type": "AGENT_NOTIFY_OPERATOR",
        "user_id": user_id,
        "note": note[:200],
        "delivery_state": "QUEUED_DRY_RUN",
        "created_at": now,
    }
    db.append("notification_outbox", record)
    return {"notification_id": notif_id, "delivery_state": "QUEUED_DRY_RUN"}
