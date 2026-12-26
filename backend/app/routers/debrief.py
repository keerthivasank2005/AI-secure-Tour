from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any, List
from datetime import datetime, timezone

from app.core.security import get_current_user, require_role
from app.models.schemas import DebriefSubmitRequest, DebriefRecordResponse
from app.db.session import db

router = APIRouter(prefix="/debrief", tags=["Post-Incident Debrief & AI Training Dataset"])


@router.post("/submit", response_model=DebriefRecordResponse)
async def submit_debrief(
    payload: DebriefSubmitRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    debrief_id = db.next_id("debrief")

    debrief_record = {
        "id": debrief_id,
        "emergency_id": payload.emergency_id,
        "user_id": current_user["sub"],
        "rating": payload.rating,
        "feedback_text": payload.feedback_text,
        "ai_risk_accuracy_rating": payload.ai_risk_accuracy_rating,
        "approved_for_training": False,
        "created_at": datetime.now(timezone.utc)
    }

    db.append("debriefs", debrief_record)

    return DebriefRecordResponse(**debrief_record)


@router.get("/list", response_model=List[DebriefRecordResponse])
async def list_debriefs(
    _user: Dict[str, Any] = Depends(require_role(["OPERATOR", "ADMIN"])),
):
    return [DebriefRecordResponse(**d) for d in reversed(db.records("debriefs"))]


@router.patch("/{debrief_id}/approve-training", response_model=DebriefRecordResponse)
async def approve_debrief_for_training(
    debrief_id: int,
    _admin: Dict[str, Any] = Depends(require_role(["ADMIN"])),
):
    for record_key, d in db.records_with_keys("debriefs"):
        if d["id"] == debrief_id:
            d["approved_for_training"] = True
            db.update_record("debriefs", record_key, d)
            return DebriefRecordResponse(**d)
    raise HTTPException(status_code=404, detail="Debrief record not found")
