from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any, List
from datetime import datetime, timezone

from app.core.config import settings
from app.core.security import require_role
from app.emergency_engine.dispatcher import emergency_hub
from app.db.session import db

router = APIRouter(prefix="/simulation", tags=["Continuous Emergency Demo Simulation Runner"])


def _require_dev_admin(user: Dict[str, Any] = Depends(require_role(["ADMIN"]))) -> Dict[str, Any]:
    if settings.ENVIRONMENT != "development":
        raise HTTPException(status_code=403, detail="Simulation endpoints are disabled outside development.")
    return user

SIMULATION_STEPS = [
    {
        "step": 1,
        "title": "1. Tourist Starts Journey",
        "description": "Tourist Keerthi begins sightseeing in Central Tourist Plaza (Safe Corridor).",
        "details": {"lat": 13.0600, "lon": 80.2500, "speed": 4.5, "zone": "Central Tourist Plaza", "expected_level": "SAFE 🟢"}
    },
    {
        "step": 2,
        "title": "2. Enters Risky Alleyways",
        "description": "Tourist walks into unlit Old Town Heritage Alleyways after sunset.",
        "details": {"lat": 13.0800, "lon": 80.2700, "speed": 3.0, "zone": "Old Town Heritage Alleyways", "expected_level": "WARNING 🟡"}
    },
    {
        "step": 3,
        "title": "3. AI Detects Elevated Risk",
        "description": "XGBoost + SHAP feature extractor flags base zone risk (+34) and night window (+18).",
        "details": {"safety_risk": 64.0, "expected_level": "HIGH 🟠"}
    },
    {
        "step": 4,
        "title": "4. Adaptive Check-In Triggered",
        "description": "System detects stationary duration (55 mins) exceeding 45 min baseline. Prompts 'Are you safe?'.",
        "details": {"prompt": "Are you safe? Please confirm."}
    },
    {
        "step": 5,
        "title": "5. Check-In Timed Out",
        "description": "No response received within timeout window. AI Safety Engine elevates status to CRITICAL.",
        "details": {"safety_risk": 91.0, "expected_level": "CRITICAL 🔴"}
    },
    {
        "step": 6,
        "title": "6. Panic-Proof UI Activated",
        "description": "Mobile app UI switches to simplified high-contrast emergency screen with massive tactile buttons.",
        "details": {"panic_mode": True}
    },
    {
        "step": 7,
        "title": "7. SOS Activated with Data Consent",
        "description": "Tourist presses SOS. Emergency Data Consent statement logged to secure audit ledger.",
        "details": {"emergency_type": "personal_safety", "consent_granted": True}
    },
    {
        "step": 8,
        "title": "8. Trust Engine Evaluation",
        "description": "Multi-signal fusion: GPS Integrity (98%) + Device Trust (95%) + Security Clean (90%) -> Emergency Trust Score = 94.2 (HIGH_CONFIDENCE).",
        "details": {"trust_score": 94.2, "trust_level": "HIGH_CONFIDENCE"}
    },
    {
        "step": 9,
        "title": "9. Realtime Operator Alert",
        "description": "Emergency beacon broadcasts to Command Dashboard & Silent Companion updates to 🔴 CRITICAL.",
        "details": {"realtime_broadcast": True}
    },
    {
        "step": 10,
        "title": "10. Operator Dispatches Police",
        "description": "Command Center operator acknowledges emergency and dispatches Triplicane Police Patrol.",
        "details": {"status": "RESPONDING", "assigned_unit": "Patrol Unit Alpha-4"}
    },
    {
        "step": 11,
        "title": "11. Emergency Resolved",
        "description": "Police unit secures tourist safety. Operator marks incident RESOLVED.",
        "details": {"status": "RESOLVED"}
    },
    {
        "step": 12,
        "title": "12. Post-Incident Debrief",
        "description": "Debrief form submitted rating AI accuracy as ACCURATE (5/5). Telemetry queued for human review.",
        "details": {"feedback": "Police arrived in 4 minutes. AI prediction highly accurate."}
    }
]


@router.get("/steps")
async def get_simulation_steps(_admin: Dict[str, Any] = Depends(_require_dev_admin)):
    return {"steps": SIMULATION_STEPS}


@router.post("/run-step/{step_number}")
async def run_scenario_step(
    step_number: int,
    _admin: Dict[str, Any] = Depends(_require_dev_admin),
):
    now = datetime.now(timezone.utc)
    tourist_id = "tourist-keerthi-01"

    if step_number == 1:
        lat, lon = 13.0600, 80.2500
        db.map_set("risk_scores", tourist_id, {
            "user_id": tourist_id,
            "safety_risk": 15.0,
            "security_risk": 5.0,
            "gps_integrity_score": 98.0,
            "device_trust_score": 95.0,
            "composite_trust_score": 93.0,
            "level": "SAFE",
            "zone_name": "Central Tourist Plaza & Police Outpost",
            "zone_type": "SAFE_HAVEN",
            "adaptive_checkin_recommended": False,
            "panic_ui_required": False,
            "shap_factors": [
                {"feature_name": "base_zone_risk", "display_name": "Safe Corridor", "impact": -14.0, "description": "Stationed in 24/7 CCTV surveillance zone"}
            ],
            "timestamp": now.isoformat()
        })
        await emergency_hub.broadcast({"type": "SIMULATION_STEP", "step": 1, "status": "SAFE"})
        return {"step": 1, "status": "executed", "result": "Tourist safe in Central Plaza"}

    elif step_number == 2 or step_number == 3:
        lat, lon = 13.0800, 80.2700
        db.map_set("risk_scores", tourist_id, {
            "user_id": tourist_id,
            "safety_risk": 64.0,
            "security_risk": 8.0,
            "gps_integrity_score": 96.0,
            "device_trust_score": 95.0,
            "composite_trust_score": 85.0,
            "level": "HIGH",
            "zone_name": "Old Town Heritage Alleyways",
            "zone_type": "WARNING",
            "adaptive_checkin_recommended": True,
            "panic_ui_required": False,
            "shap_factors": [
                {"feature_name": "base_zone_risk", "display_name": "Old Town Alleyways Risk", "impact": 32.5, "description": "Pedestrian alleyways with low lighting"},
                {"feature_name": "is_night", "display_name": "Nighttime Vulnerability", "impact": 18.2, "description": "Late evening transit window"}
            ],
            "timestamp": now.isoformat()
        })
        await emergency_hub.broadcast({"type": "SIMULATION_STEP", "step": step_number, "status": "HIGH"})
        return {"step": step_number, "status": "executed", "result": "Tourist entered risky zone, AI elevated risk to HIGH"}

    elif step_number == 4 or step_number == 5:
        db.map_set("risk_scores", tourist_id, {
            "user_id": tourist_id,
            "safety_risk": 92.0,
            "security_risk": 10.0,
            "gps_integrity_score": 97.0,
            "device_trust_score": 95.0,
            "composite_trust_score": 94.0,
            "level": "CRITICAL",
            "zone_name": "Old Town Heritage Alleyways",
            "zone_type": "WARNING",
            "adaptive_checkin_recommended": True,
            "panic_ui_required": True,
            "shap_factors": [
                {"feature_name": "inactivity_timeout", "display_name": "Check-In Unanswered", "impact": 42.0, "description": "Tourist stationary for 55m with no response"},
                {"feature_name": "base_zone_risk", "display_name": "Old Town Alleyways Risk", "impact": 32.5, "description": "Pedestrian alleyways with low lighting"}
            ],
            "timestamp": now.isoformat()
        })
        await emergency_hub.broadcast({"type": "SIMULATION_STEP", "step": step_number, "status": "CRITICAL"})
        return {"step": step_number, "status": "executed", "result": "Check-in timed out. Risk escalated to CRITICAL. Panic UI triggered."}

    elif step_number in [6, 7, 8, 9]:
        emg_id = db.next_id("emergency")
        emg_record = {
            "id": emg_id,
            "user_id": tourist_id,
            "tourist_name": "Keerthi (Tourist)",
            "emergency_type": "personal_safety",
            "latitude": 13.0800,
            "longitude": 80.2700,
            "status": "NEW",
            "safety_risk": 94.0,
            "security_risk": 8.0,
            "emergency_trust_score": 94.8,
            "trust_level": "HIGH_CONFIDENCE",
            "shap_factors": [
                {"feature_name": "sos_active", "display_name": "SOS Beacon Fired", "impact": 48.0, "description": "Distress trigger with verified user consent"},
                {"feature_name": "gps_integrity", "display_name": "GPS Integrity (98%)", "impact": 24.0, "description": "Physics telemetry verified authentic"}
            ],
            "assigned_operator": None,
            "operator_notes": None,
            "created_at": now,
            "updated_at": now
        }
        db.append("emergencies", emg_record)
        await emergency_hub.broadcast({"type": "NEW_EMERGENCY_SOS", "emergency": emg_record})
        return {"step": step_number, "status": "executed", "emergency_id": emg_id, "result": "SOS created and broadcasted to Operator Dashboard."}

    elif step_number == 10:
        emergency_records = db.records_with_keys("emergencies")
        if emergency_records:
            target_key, target = emergency_records[-1]
            target["status"] = "RESPONDING"
            target["assigned_operator"] = "Rajesh Kumar (Command Center)"
            target["operator_notes"] = "Triplicane Police Patrol Alpha-4 dispatched. ETA 3 minutes."
            db.update_record("emergencies", target_key, target)
            await emergency_hub.broadcast({
                "type": "EMERGENCY_STATUS_UPDATED",
                "emergency_id": target["id"],
                "status": "RESPONDING"
            })
            return {"step": 10, "status": "executed", "result": "Emergency updated to RESPONDING"}
        return {"step": 10, "status": "no_emergency"}

    elif step_number == 11:
        emergency_records = db.records_with_keys("emergencies")
        if emergency_records:
            target_key, target = emergency_records[-1]
            target["status"] = "RESOLVED"
            target["resolved_at"] = now
            db.update_record("emergencies", target_key, target)
            await emergency_hub.broadcast({
                "type": "EMERGENCY_STATUS_UPDATED",
                "emergency_id": target["id"],
                "status": "RESOLVED"
            })
            return {"step": 11, "status": "executed", "result": "Emergency successfully RESOLVED"}
        return {"step": 11, "status": "no_emergency"}

    elif step_number == 12:
        emergency_records = db.records("emergencies")
        db.append("debriefs", {
            "id": db.next_id("debrief"),
            "emergency_id": emergency_records[-1]["id"] if emergency_records else 101,
            "user_id": tourist_id,
            "rating": 5,
            "feedback_text": "Response was extremely rapid. AI risk prediction and Panic UI worked flawlessly.",
            "ai_risk_accuracy_rating": "ACCURATE",
            "approved_for_training": True,
            "created_at": now
        })
        return {"step": 12, "status": "executed", "result": "Post-incident debrief saved and approved for ML evaluation"}

    return {"step": step_number, "status": "unknown"}
