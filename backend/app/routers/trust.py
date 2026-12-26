from fastapi import APIRouter, Depends
from typing import Dict, Any
from app.core.security import require_role
from app.models.schemas import GPSIntegrityReport
from app.trust_engine.gps_integrity import gps_integrity_engine
from app.trust_engine.emergency_trust import emergency_trust_engine

router = APIRouter(prefix="/trust", tags=["GPS Integrity & Emergency Trust Engine"])


@router.post("/evaluate-gps", response_model=GPSIntegrityReport)
async def evaluate_gps(
    payload: Dict[str, Any],
    _user: Dict[str, Any] = Depends(require_role(["OPERATOR", "ADMIN"])),
):
    user_id = payload.get("user_id", _user["sub"])
    lat = float(payload.get("latitude", 13.0600))
    lon = float(payload.get("longitude", 80.2500))
    is_mock = bool(payload.get("is_mock", False))
    speed = float(payload.get("speed", 0.0))

    report = gps_integrity_engine.evaluate_telemetry(
        user_id=user_id,
        current_lat=lat,
        current_lon=lon,
        is_mock=is_mock,
        reported_speed=speed
    )
    return GPSIntegrityReport(**report)


@router.post("/evaluate-emergency-trust")
async def evaluate_emergency_trust(
    payload: Dict[str, Any],
    _user: Dict[str, Any] = Depends(require_role(["OPERATOR", "ADMIN"])),
):
    safety_risk = float(payload.get("safety_risk", 80.0))
    security_risk = float(payload.get("security_risk", 10.0))
    gps_integrity = float(payload.get("gps_integrity", 95.0))
    device_trust = float(payload.get("device_trust", 90.0))

    result = emergency_trust_engine.compute_emergency_trust(
        safety_risk=safety_risk,
        security_risk=security_risk,
        gps_integrity=gps_integrity,
        device_trust=device_trust
    )
    return result
