from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List
from datetime import datetime, timezone

from app.models.schemas import DebriefSubmitRequest, DebriefRecordResponse
from app.db.session import db

router = APIRouter(prefix="/debrief", tags=["Post-Incident Debrief & AI Training Dataset"])


@router.post("/submit", response_model=DebriefRecordResponse)
async def submit_debrief(payload: DebriefSubmitRequest):
    db._debrief_id_seq += 1
    debrief_id = db._debrief_id_seq

    debrief_record = {
        "id": debrief_id,
        "emergency_id": payload.emergency_id,
        "user_id": payload.user_id,
        "rating": payload.rating,
        "feedback_text": payload.feedback_text,
        "ai_risk_accuracy_rating": payload.ai_risk_accuracy_rating,
        "approved_for_training": False,
        "created_at": datetime.now(timezone.utc)
    }

    db.debriefs.append(debrief_record)

    return DebriefRecordResponse(**debrief_record)


@router.get("/list", response_model=List[DebriefRecordResponse])
async def list_debriefs():
    return [DebriefRecordResponse(**d) for d in reversed(db.debriefs)]


@router.patch("/{debrief_id}/approve-training", response_model=DebriefRecordResponse)
async def approve_debrief_for_training(debrief_id: int):
    for d in db.debriefs:
        if d["id"] == debrief_id:
            d["approved_for_training"] = True
            return DebriefRecordResponse(**d)
    raise HTTPException(status_code=404, detail="Debrief record not found")
