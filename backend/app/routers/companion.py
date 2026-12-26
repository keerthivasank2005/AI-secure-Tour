from fastapi import APIRouter, Depends, HTTPException
from typing import Any, Dict
from datetime import datetime, timezone
from app.core.security import ensure_owner_or_role, get_current_user
from app.models.schemas import CompanionStatus
from app.db.session import db

router = APIRouter(prefix="/companion", tags=["Silent Companion Mode (Privacy-Preserving)"])


@router.get("/status/{tourist_id}", response_model=CompanionStatus)
async def get_silent_companion_status(
    tourist_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    ensure_owner_or_role(current_user, tourist_id, ("OPERATOR", "ADMIN"))
    profile = db.map_get("profiles", tourist_id)
    tourist_name = profile["full_name"] if profile else "Tourist"

    active_sos = False
    for e in db.records("emergencies"):
        if e.get("user_id") == tourist_id and e.get("status") in ["NEW", "ACKNOWLEDGED", "RESPONDING"]:
            active_sos = True
            break

    score_data = db.map_get("risk_scores", tourist_id, {})
    level = "CRITICAL" if active_sos else score_data.get("level", "SAFE")

    if level == "SAFE":
        msg = f"{tourist_name} is in a designated safe corridor. All telemetry normal."
    elif level == "WARNING":
        msg = f"{tourist_name} is in an elevated risk zone. Adaptive check-in scheduled."
    else:
        msg = f"ALERT: {tourist_name} has an active emergency alert. Response teams notified."

    return CompanionStatus(
        tourist_id=tourist_id,
        tourist_name=tourist_name,
        safety_level=level,
        last_checkin_time=datetime.now(timezone.utc),
        active_group="Chennai Heritage Explorers",
        is_sos_active=active_sos,
        message=msg
    )
