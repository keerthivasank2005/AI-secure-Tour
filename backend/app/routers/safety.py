from fastapi import APIRouter, Depends, HTTPException, Query, Request
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone

from app.core.security import ensure_owner_or_role, get_current_user
from app.models.schemas import LocationUpdate, RiskScoreResponse, RiskZone, CheckinAction, SHAPFactor
from app.ai_engine.features import FeatureExtractor
from app.ai_engine.isolation_forest import anomaly_detector
from app.ai_engine.xgb_model import risk_model
from app.ai_engine.shap_explainer import shap_engine
from app.ai_engine.adaptive_checkin import adaptive_checkin_engine
from app.security_engine.security_risk import security_risk_engine
from app.trust_engine.gps_integrity import gps_integrity_engine
from app.trust_engine.emergency_trust import emergency_trust_engine
from app.emergency_engine.dispatcher import emergency_hub
from app.db.session import db

router = APIRouter(prefix="/safety", tags=["AI Safety Engine"])


@router.get("/risk-zones", response_model=List[RiskZone])
async def get_risk_zones():
    return [RiskZone(**z) for z in db.records("risk_zones")]


@router.post("/telemetry", response_model=RiskScoreResponse)
async def ingest_telemetry(
    payload: LocationUpdate,
    request: Request,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    user_id = current_user["sub"]
    client_ip = request.client.host if request.client else "127.0.0.1"
    now = payload.timestamp or datetime.now(timezone.utc)

    gps_report = gps_integrity_engine.evaluate_telemetry(
        user_id=user_id,
        current_lat=payload.latitude,
        current_lon=payload.longitude,
        current_time=now,
        is_mock=bool(payload.is_mock),
        reported_speed=payload.speed or 0.0,
        accuracy=payload.accuracy or 5.0
    )

    inactivity_mins = 0.0
    if payload.speed < 1.0:
        stationary_count = 0
        for pt in reversed(db.map_get("locations", user_id, [])):
            if pt.get("speed", 0.0) < 1.0:
                stationary_count += 1
            else:
                break
        inactivity_mins = float(stationary_count * 2.5)

    features = FeatureExtractor.extract_features(
        latitude=payload.latitude,
        longitude=payload.longitude,
        speed=payload.speed or 0.0,
        timestamp=now,
        inactivity_minutes=inactivity_mins,
        baseline_inactivity_minutes=adaptive_checkin_engine.get_user_baseline(user_id),
        risk_zones=db.records("risk_zones")
    )

    iso_res = anomaly_detector.detect_anomaly(features["feature_vector"])
    risk_pred = risk_model.predict_risk_score(features["feature_vector"])
    safety_risk = risk_pred["safety_risk_score"]

    shap_factors_raw = shap_engine.explain(features["feature_vector"], features)
    shap_factors = [SHAPFactor(**sf) for sf in shap_factors_raw]

    checkin_eval = adaptive_checkin_engine.evaluate_checkin_need(
        user_id=user_id,
        current_inactivity_minutes=inactivity_mins,
        zone_type=features["zone_type"],
        current_risk_score=safety_risk
    )

    sec_risk_res = security_risk_engine.calculate_score()
    sec_risk = sec_risk_res["security_risk_score"]

    trust_res = emergency_trust_engine.compute_emergency_trust(
        safety_risk=safety_risk,
        security_risk=sec_risk,
        gps_integrity=gps_report["integrity_score"],
        device_trust=95.0
    )

    response_score = RiskScoreResponse(
        user_id=user_id,
        safety_risk=safety_risk,
        security_risk=sec_risk,
        gps_integrity_score=gps_report["integrity_score"],
        device_trust_score=95.0,
        composite_trust_score=trust_res["emergency_trust_score"],
        level=risk_pred["level"],
        shap_factors=shap_factors,
        zone_name=features["zone_name"],
        zone_type=features["zone_type"],
        adaptive_checkin_recommended=checkin_eval["should_prompt_checkin"],
        panic_ui_required=(risk_pred["level"] == "CRITICAL"),
        timestamp=now
    )

    db.map_set("risk_scores", user_id, response_score.model_dump())

    if risk_pred["level"] in ["HIGH", "CRITICAL"]:
        await emergency_hub.broadcast({
            "type": "RISK_ALERT",
            "user_id": user_id,
            "level": risk_pred["level"],
            "safety_risk": safety_risk,
            "zone_name": features["zone_name"],
            "location": {"latitude": payload.latitude, "longitude": payload.longitude},
            "timestamp": now.isoformat()
        })

    return response_score


@router.get("/risk-score/{tourist_id}", response_model=RiskScoreResponse)
async def get_risk_score(
    tourist_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    ensure_owner_or_role(current_user, tourist_id, ("OPERATOR", "ADMIN"))
    risk_score = db.map_get("risk_scores", tourist_id)
    if risk_score is not None:
        return RiskScoreResponse(**risk_score)

    return RiskScoreResponse(
        user_id=tourist_id,
        safety_risk=12.0,
        security_risk=5.0,
        gps_integrity_score=98.0,
        device_trust_score=95.0,
        composite_trust_score=92.0,
        level="SAFE",
        shap_factors=[
            SHAPFactor(
                feature_name="base_zone_risk",
                display_name="Safe Zone Corridor",
                impact=-15.0,
                description="Located in monitored central area"
            ),
            SHAPFactor(
                feature_name="speed",
                display_name="Normal Walking Velocity",
                impact=-5.0,
                description="Consistent pedestrian velocity"
            )
        ],
        zone_name="Central Tourist Plaza",
        zone_type="SAFE_HAVEN",
        adaptive_checkin_recommended=False,
        panic_ui_required=False,
        timestamp=datetime.now(timezone.utc)
    )


@router.post("/checkin/respond")
async def respond_checkin(
    payload: CheckinAction,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    user_id = current_user["sub"]
    risk_score = db.map_get("risk_scores", user_id)
    if payload.response == "SAFE":
        adaptive_checkin_engine.update_user_baseline(user_id, 45.0)
        if risk_score is not None:
            risk_score["safety_risk"] = min(25.0, risk_score["safety_risk"])
            risk_score["level"] = "SAFE"
            risk_score["adaptive_checkin_recommended"] = False
            risk_score["panic_ui_required"] = False
            db.map_set("risk_scores", user_id, risk_score)
        return {"status": "ok", "message": "Check-in confirmed safe. Baseline updated."}
    elif payload.response == "TIMEOUT":
        raise HTTPException(
            status_code=422,
            detail="TIMEOUT cannot be submitted by clients; only the server escalates timers.",
        )
    else:
        return {"status": "sos_suggested", "message": "Initiating SOS sequence"}


@router.get("/heatmap")
async def get_safety_heatmap():
    heatmap_points = []
    for zone in db.records("risk_zones"):
        coords = zone.get("coordinates", [])
        if coords:
            avg_lat = sum(p[0] for p in coords) / len(coords)
            avg_lon = sum(p[1] for p in coords) / len(coords)
            heatmap_points.append({
                "latitude": avg_lat,
                "longitude": avg_lon,
                "intensity": zone.get("base_risk", 20) / 100.0,
                "zone_name": zone.get("name"),
                "zone_type": zone.get("zone_type")
            })
    return {"heatmap_points": heatmap_points}
