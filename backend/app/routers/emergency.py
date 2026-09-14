from fastapi import APIRouter, HTTPException, status, Request
from typing import Dict, Any, List
from datetime import datetime, timezone

from app.models.schemas import SOSRequest, EmergencyResponse, EmergencyStatusUpdate, SHAPFactor
from app.trust_engine.gps_integrity import gps_integrity_engine
from app.trust_engine.emergency_trust import emergency_trust_engine
from app.emergency_engine.dispatcher import emergency_hub
from app.db.session import db

router = APIRouter(prefix="/emergency", tags=["Emergency Response & SOS"])

NEARBY_EMERGENCY_SERVICES = [
    {
        "id": 1,
        "name": "Rajiv Gandhi Government General Hospital (RGGGH)",
        "service_type": "HOSPITAL",
        "phone": "108",
        "latitude": 13.0800,
        "longitude": 80.2780,
        "address": "EVR Periyar Salai, Park Town, Chennai",
        "distance_approx_km": 1.2,
        "is_trauma_center": True
    },
    {
        "id": 2,
        "name": "D-1 Triplicane Police Station & Tourist Assistance",
        "service_type": "POLICE",
        "phone": "100 / 112",
        "latitude": 13.0610,
        "longitude": 80.2730,
        "address": "Triplicane High Rd, Triplicane, Chennai",
        "distance_approx_km": 0.8,
        "is_trauma_center": False
    },
    {
        "id": 3,
        "name": "Marina Beach Tourist Police & Life Guard Post",
        "service_type": "POLICE",
        "phone": "112",
        "latitude": 13.0500,
        "longitude": 80.2810,
        "address": "Kamarajar Salai, Marina Promenade, Chennai",
        "distance_approx_km": 1.5,
        "is_trauma_center": False
    },
    {
        "id": 4,
        "name": "Mylapore Fire & Rescue Operations Center",
        "service_type": "FIRE",
        "phone": "101",
        "latitude": 13.0380,
        "longitude": 80.2670,
        "address": "Kutchery Rd, Mylapore, Chennai",
        "distance_approx_km": 2.1,
        "is_trauma_center": False
    }
]


@router.post("/sos", response_model=EmergencyResponse)
async def trigger_sos(payload: SOSRequest, request: Request):
    user_id = payload.tourist_id
    now = datetime.now(timezone.utc)
    client_ip = request.client.host if request.client else "127.0.0.1"

    gps_report = gps_integrity_engine.evaluate_telemetry(
        user_id=user_id,
        current_lat=payload.latitude,
        current_lon=payload.longitude,
        reported_speed=payload.speed or 0.0
    )

    current_safety_score = 92.0
    if user_id in db.risk_scores:
        current_safety_score = max(80.0, db.risk_scores[user_id].get("safety_risk", 80.0))

    security_risk = 10.0
    
    trust_eval = emergency_trust_engine.compute_emergency_trust(
        safety_risk=current_safety_score,
        security_risk=security_risk,
        gps_integrity=gps_report["integrity_score"],
        device_trust=92.0
    )

    if payload.consent:
        db.consent_logs.append({
            "user_id": user_id,
            "emergency_type": payload.emergency_type,
            "shared_data_types": ["current_location", "medical_info", "route", "device_telemetry"],
            "consent_statement": "Tourist explicitly consented to share real-time coordinates and safety profile for SOS dispatch.",
            "ip_address": client_ip,
            "granted_at": now
        })

    db._emergency_id_seq += 1
    emergency_id = db._emergency_id_seq
    
    shap_factors = [
        SHAPFactor(
            feature_name="sos_active",
            display_name="Explicit SOS Button Trigger",
            impact=45.0,
            description=f"Tourist explicitly triggered {payload.emergency_type.upper()} distress beacon"
        ),
        SHAPFactor(
            feature_name="gps_verified",
            display_name="GPS Telemetry Integrity",
            impact=25.0 if gps_report["is_valid"] else -30.0,
            description=gps_report["recommendation"]
        ),
        SHAPFactor(
            feature_name="trust_fusion",
            display_name="Emergency Trust Engine Level",
            impact=20.0,
            description=trust_eval["guidance"]
        )
    ]

    emergency_record = {
        "id": emergency_id,
        "user_id": user_id,
        "tourist_name": payload.tourist_name or "Tourist Keerthi",
        "emergency_type": payload.emergency_type,
        "latitude": payload.latitude,
        "longitude": payload.longitude,
        "status": "NEW",
        "safety_risk": current_safety_score,
        "security_risk": security_risk,
        "emergency_trust_score": trust_eval["emergency_trust_score"],
        "trust_level": trust_eval["trust_level"],
        "shap_factors": [sf.model_dump() for sf in shap_factors],
        "assigned_operator": None,
        "operator_notes": None,
        "created_at": now,
        "updated_at": now
    }

    db.emergencies.append(emergency_record)

    await emergency_hub.broadcast({
        "type": "NEW_EMERGENCY_SOS",
        "emergency": emergency_record
    })

    return EmergencyResponse(**emergency_record)


@router.get("/list", response_model=List[EmergencyResponse])
async def list_emergencies():
    return [EmergencyResponse(**e) for e in reversed(db.emergencies)]


@router.get("/services")
async def get_nearby_services():
    return {"services": NEARBY_EMERGENCY_SERVICES}


@router.get("/{emergency_id}", response_model=EmergencyResponse)
async def get_emergency(emergency_id: int):
    for e in db.emergencies:
        if e["id"] == emergency_id:
            return EmergencyResponse(**e)
    raise HTTPException(status_code=404, detail="Emergency record not found")


@router.patch("/{emergency_id}/status", response_model=EmergencyResponse)
async def update_emergency_status(emergency_id: int, payload: EmergencyStatusUpdate):
    for e in db.emergencies:
        if e["id"] == emergency_id:
            e["status"] = payload.status
            e["updated_at"] = datetime.now(timezone.utc)
            if payload.operator_id:
                e["assigned_operator"] = payload.operator_id
            if payload.operator_notes:
                e["operator_notes"] = payload.operator_notes
            
            await emergency_hub.broadcast({
                "type": "EMERGENCY_STATUS_UPDATED",
                "emergency_id": emergency_id,
                "status": payload.status,
                "operator_id": payload.operator_id,
                "notes": payload.operator_notes
            })
            return EmergencyResponse(**e)
    raise HTTPException(status_code=404, detail="Emergency record not found")
