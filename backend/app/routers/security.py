from fastapi import APIRouter, Request, HTTPException
from typing import Dict, Any, List
from datetime import datetime, timezone

from app.security_engine.honeytoken import honeytoken_manager
from app.security_engine.security_risk import security_risk_engine
from app.security_engine.abuse_detector import abuse_detector
from app.emergency_engine.dispatcher import emergency_hub
from app.db.session import db

router = APIRouter(prefix="/security", tags=["Cybersecurity Engine & SOC"])


@router.get("/internal-debug-keys")
@router.post("/internal-debug-keys")
async def honeytoken_debug_keys(request: Request):
    client_ip = request.client.host if request.client else "127.0.0.1"
    headers_dict = dict(request.headers)
    user_agent = headers_dict.get("user-agent", "Unknown")

    alert = honeytoken_manager.record_trigger(
        endpoint="/security/internal-debug-keys",
        client_ip=client_ip,
        user_agent=user_agent,
        headers=headers_dict
    )

    await emergency_hub.broadcast({
        "type": "CYBER_SECURITY_ALERT",
        "event_type": "HONEYTOKEN_TRIGGERED",
        "severity": "CRITICAL",
        "client_ip": client_ip,
        "endpoint": "/security/internal-debug-keys",
        "timestamp": datetime.now(timezone.utc).isoformat()
    })

    return {
        "status": "error",
        "code": "AUTH_KEY_EXPIRED",
        "hint": "Internal master debug session revoked."
    }


@router.get("/status")
async def get_security_status(request: Request):
    client_ip = request.client.host if request.client else "127.0.0.1"
    req_rate = abuse_detector.record_request(client_ip)
    failed_logins = len([e for e in db.security_events if e.get("event_type") == "FAILED_LOGIN_ATTEMPT"])
    honeytoken_hits = len(db.honeytoken_hits)
    gps_anomalies_count = len(db.gps_anomalies)

    sec_score_res = security_risk_engine.calculate_score(
        failed_logins=failed_logins,
        request_rate_per_min=req_rate,
        honeytoken_hits=honeytoken_hits
    )

    return {
        "security_risk_score": sec_score_res["security_risk_score"],
        "security_level": sec_score_res["level"],
        "total_security_events": len(db.security_events),
        "failed_login_count": failed_logins,
        "honeytoken_hits_count": honeytoken_hits,
        "gps_anomalies_count": gps_anomalies_count,
        "active_client_request_rate": req_rate,
        "recent_events": list(reversed(db.security_events[-10:]))
    }


@router.get("/events")
async def get_security_events():
    return {"events": list(reversed(db.security_events))}


@router.get("/honeytoken-hits")
async def get_honeytoken_hits():
    return {"honeytoken_hits": list(reversed(db.honeytoken_hits))}


@router.get("/gps-anomalies")
async def get_gps_anomalies():
    return {"gps_anomalies": list(reversed(db.gps_anomalies))}
