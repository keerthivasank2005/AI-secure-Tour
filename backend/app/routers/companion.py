from fastapi import APIRouter, HTTPException
from datetime import datetime, timezone
from app.models.schemas import CompanionStatus
from app.db.session import db

router = APIRouter(prefix="/companion", tags=["Silent Companion Mode (Privacy-Preserving)"])


@router.get("/status/{tourist_id}", response_model=CompanionStatus)
async def get_silent_companion_status(tourist_id: str):
    profile = db.profiles.get(tourist_id)
    tourist_name = profile["full_name"] if profile else "Tourist"

    active_sos = False
    for e in db.emergencies:
        if e.get("user_id") == tourist_id and e.get("status") in ["NEW", "ACKNOWLEDGED", "RESPONDING"]:
            active_sos = True
            break

    score_data = db.risk_scores.get(tourist_id, {})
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
