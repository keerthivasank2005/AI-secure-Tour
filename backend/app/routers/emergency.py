import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status

from app.core.audit import record_audit_event
from app.core.security import ensure_owner_or_role, get_current_user, normalize_role, require_role
from app.db.session import db
from app.emergency_engine.dispatcher import emergency_hub
from app.emergency_engine.notifications import push_notifier
from app.models.schemas import (
    AuditLogEntry,
    EmergencyResponse,
    EmergencyStatusUpdate,
    EmergencyTypeUpdate,
    SHAPFactor,
    SOSRequest,
)
from app.trust_engine.emergency_trust import emergency_trust_engine
from app.trust_engine.gps_integrity import gps_integrity_engine

logger = logging.getLogger("ai_securetour.emergency")

router = APIRouter(prefix="/emergency", tags=["Emergency Response & SOS"])

ALLOWED_EMERGENCY_TYPES = {
    "unspecified",
    "personal_safety",
    "medical",
    "accident",
    "lost",
    "other",
}

ALLOWED_STATUS_TRANSITIONS: Dict[str, set[str]] = {
    "NEW": {"ACKNOWLEDGED", "RESPONDING", "RESOLVED", "CANCELLED_BY_USER"},
    "ACKNOWLEDGED": {"RESPONDING", "RESOLVED"},
    "RESPONDING": {"RESOLVED"},
    "RESOLVED": set(),
    "CANCELLED_BY_USER": set(),
}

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
        "is_trauma_center": True,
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
        "is_trauma_center": False,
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
        "is_trauma_center": False,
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
        "is_trauma_center": False,
    },
]


def _find_by_idempotency_key(user_id: str, idempotency_key: str) -> Optional[Dict[str, Any]]:
    for record in db.records("emergencies"):
        if record.get("user_id") == user_id and record.get("idempotency_key") == idempotency_key:
            return record
    return None


def _enrich_emergency_best_effort(
    record_key: str,
    emergency_record: Dict[str, Any],
    payload: SOSRequest,
) -> Dict[str, Any]:
    """Post-commit, non-blocking enrichment. Failures NEVER affect SOS confirmation."""
    try:
        gps_report = gps_integrity_engine.evaluate_telemetry(
            user_id=emergency_record["user_id"],
            current_lat=payload.latitude,
            current_lon=payload.longitude,
            reported_speed=payload.speed or 0.0,
        )

        risk_score = db.map_get("risk_scores", emergency_record["user_id"])
        current_safety_score = (
            float(risk_score.get("safety_risk", 80.0)) if risk_score is not None else 80.0
        )
        security_risk = 10.0

        trust_eval = emergency_trust_engine.compute_emergency_trust(
            safety_risk=current_safety_score,
            security_risk=security_risk,
            gps_integrity=gps_report["integrity_score"],
            device_trust=92.0,
        )

        shap_factors = [
            SHAPFactor(
                feature_name="sos_active",
                display_name="Explicit SOS Button Trigger",
                impact=45.0,
                description=(
                    f"Tourist explicitly triggered "
                    f"{(emergency_record['emergency_type'] or 'unspecified').upper()} distress beacon"
                ),
            ),
            SHAPFactor(
                feature_name="gps_verified",
                display_name="GPS Signal Check",
                impact=25.0 if gps_report["is_valid"] else -30.0,
                description=gps_report["recommendation"],
            ),
            SHAPFactor(
                feature_name="trust_fusion",
                display_name="Emergency Trust (Operator Advisory)",
                impact=20.0,
                description=trust_eval["guidance"],
            ),
        ]

        emergency_record["safety_risk"] = current_safety_score
        emergency_record["security_risk"] = security_risk
        emergency_record["emergency_trust_score"] = trust_eval["emergency_trust_score"]
        emergency_record["trust_level"] = trust_eval["trust_level"]
        emergency_record["shap_factors"] = [sf.model_dump() for sf in shap_factors]
        emergency_record["updated_at"] = datetime.now(timezone.utc)
        db.update_record("emergencies", record_key, emergency_record)
    except Exception:
        logger.exception(
            "Post-SOS enrichment failed for emergency_id=%s; keeping committed record.",
            emergency_record.get("id"),
        )
    return emergency_record


@router.post("/sos", response_model=EmergencyResponse, status_code=status.HTTP_201_CREATED)
async def trigger_sos(
    payload: SOSRequest,
    request: Request,
    response: Response,
    idempotency_key_header: Optional[str] = Header(default=None, alias="Idempotency-Key"),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    # Identity comes ONLY from the verified auth token, never from the request body.
    user_id = current_user["sub"]
    idem_key = (idempotency_key_header or payload.idempotency_key or "").strip() or None

    if idem_key:
        existing = _find_by_idempotency_key(user_id, idem_key)
        if existing is not None:
            response.status_code = status.HTTP_200_OK
            return EmergencyResponse(**existing)

    now = datetime.now(timezone.utc)
    emergency_id = db.next_id("emergency")

    emergency_record: Dict[str, Any] = {
        "id": emergency_id,
        "user_id": user_id,
        "tourist_name": payload.tourist_name or current_user.get("email", "Tourist"),
        "emergency_type": payload.emergency_type or "unspecified",
        "latitude": (
            payload.latitude
            if payload.consent is None or payload.consent.share_exact_location
            else round(payload.latitude, 2)
        ),
        "longitude": (
            payload.longitude
            if payload.consent is None or payload.consent.share_exact_location
            else round(payload.longitude, 2)
        ),
        "status": "NEW",
        "is_demo": bool(payload.is_demo),
        "safety_risk": None,
        "security_risk": None,
        "emergency_trust_score": None,
        "trust_level": "PENDING",
        "shap_factors": [],
        "idempotency_key": idem_key,
        "assigned_operator": None,
        "operator_notes": None,
        "created_at": now,
        "updated_at": now,
    }

    # FAST PATH: commit SOS record FIRST, before any scoring or notifications.
    record_key = f"item:{emergency_id}"
    db.update_record("emergencies", record_key, emergency_record)

    if payload.consent:
        shared_data_types = [
            data_type
            for enabled, data_type in (
                (payload.consent.share_exact_location, "current_location"),
                (payload.consent.share_medical_info, "medical_info"),
                (payload.consent.share_last_known_route, "route"),
                (payload.consent.share_device_telemetry, "device_telemetry"),
            )
            if enabled
        ]
        db.append(
            "consent_logs",
            {
                "user_id": user_id,
                "emergency_id": emergency_id,
                "emergency_type": emergency_record["emergency_type"],
                "shared_data_types": shared_data_types,
                "consent_statement": "Tourist explicitly selected the data types shared for SOS dispatch.",
                "granted_at": now,
            },
        )

    # Best-effort enrichment and notification run ONLY AFTER commit.
    emergency_record = _enrich_emergency_best_effort(record_key, emergency_record, payload)
    try:
        push_notifier.notify_new_sos(emergency_record)
    except Exception:
        logger.exception("Notification dispatch failed for emergency_id=%s (non-fatal).", emergency_id)

    try:
        await emergency_hub.broadcast(
            {
                "type": "NEW_EMERGENCY_SOS",
                "emergency": {
                    "id": emergency_record["id"],
                    "status": emergency_record["status"],
                    "emergency_type": emergency_record["emergency_type"],
                    "is_demo": emergency_record["is_demo"],
                    "trust_level": emergency_record["trust_level"],
                },
            }
        )
    except Exception:
        logger.warning("Realtime broadcast failed for emergency_id=%s", emergency_id)

    return EmergencyResponse(**emergency_record)


@router.patch("/{emergency_id}/type", response_model=EmergencyResponse)
async def update_emergency_type(
    emergency_id: int,
    payload: EmergencyTypeUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    requested_type = payload.emergency_type.strip().lower()
    if requested_type not in ALLOWED_EMERGENCY_TYPES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Invalid emergency_type. Allowed: {sorted(ALLOWED_EMERGENCY_TYPES)}",
        )

    for record_key, e in db.records_with_keys("emergencies"):
        if e["id"] == emergency_id:
            if e["user_id"] != current_user["sub"]:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Only the tourist who triggered this SOS can set its emergency type.",
                )
            e["emergency_type"] = requested_type
            e["updated_at"] = datetime.now(timezone.utc)
            db.update_record("emergencies", record_key, e)
            return EmergencyResponse(**e)
    raise HTTPException(status_code=404, detail="Emergency record not found")


@router.get("/mine", response_model=List[EmergencyResponse])
async def list_my_emergencies(current_user: Dict[str, Any] = Depends(get_current_user)):
    user_id = current_user["sub"]
    return [
        EmergencyResponse(**e)
        for e in reversed(db.records("emergencies"))
        if e.get("user_id") == user_id
    ]


@router.get("/list", response_model=List[EmergencyResponse])
async def list_emergencies(
    operator: Dict[str, Any] = Depends(require_role(["OPERATOR", "ADMIN"])),
):
    record_audit_event(
        actor=operator,
        action="LIST_EMERGENCIES",
        target_table="emergencies",
        reason="Operator triage queue view",
    )
    return [EmergencyResponse(**e) for e in reversed(db.records("emergencies"))]


@router.get("/services")
async def get_nearby_services():
    return {"services": NEARBY_EMERGENCY_SERVICES}


@router.get("/{emergency_id}/audit", response_model=List[AuditLogEntry])
async def get_emergency_audit_logs(
    emergency_id: int,
    _admin: Dict[str, Any] = Depends(require_role(["ADMIN"])),
):
    target = str(emergency_id)
    return [
        AuditLogEntry(**entry)
        for entry in db.records("audit_logs")
        if entry.get("target_table") == "emergencies" and entry.get("target_id") == target
    ]


@router.get("/{emergency_id}", response_model=EmergencyResponse)
async def get_emergency(
    emergency_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    for e in db.records("emergencies"):
        if e["id"] == emergency_id:
            ensure_owner_or_role(current_user, e["user_id"], ("OPERATOR", "ADMIN"))
            if normalize_role(current_user.get("role")) in {"OPERATOR", "ADMIN"} and current_user["sub"] != e["user_id"]:
                record_audit_event(
                    actor=current_user,
                    action="VIEW_EMERGENCY",
                    target_table="emergencies",
                    target_id=str(emergency_id),
                    reason="Operator incident inspection",
                )
            return EmergencyResponse(**e)
    raise HTTPException(status_code=404, detail="Emergency record not found")


@router.patch("/{emergency_id}/status", response_model=EmergencyResponse)
async def update_emergency_status(
    emergency_id: int,
    payload: EmergencyStatusUpdate,
    operator: Dict[str, Any] = Depends(require_role(["OPERATOR", "ADMIN"])),
):
    new_status = payload.status.strip().upper()
    for record_key, e in db.records_with_keys("emergencies"):
        if e["id"] == emergency_id:
            current_status = str(e.get("status", "NEW")).upper()
            allowed_next = ALLOWED_STATUS_TRANSITIONS.get(current_status, set())
            if new_status not in allowed_next:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Invalid status transition from '{current_status}' to '{new_status}'.",
                )

            e["status"] = new_status
            e["updated_at"] = datetime.now(timezone.utc)
            e["assigned_operator"] = payload.operator_id or operator.get("sub")
            if payload.operator_notes:
                e["operator_notes"] = payload.operator_notes
            if new_status == "RESOLVED":
                e["resolved_at"] = e["updated_at"]

            db.update_record("emergencies", record_key, e)

            record_audit_event(
                actor=operator,
                action=f"UPDATE_STATUS_{new_status}",
                target_table="emergencies",
                target_id=str(emergency_id),
                reason=f"Transitioned {current_status} -> {new_status}",
            )
            try:
                push_notifier.notify_status_change(e)
            except Exception:
                logger.exception("Status notification failed for emergency_id=%s (non-fatal).", emergency_id)

            try:
                await emergency_hub.broadcast(
                    {
                        "type": "EMERGENCY_STATUS_UPDATED",
                        "emergency_id": emergency_id,
                        "status": new_status,
                        "operator_id": e["assigned_operator"],
                    }
                )
            except Exception:
                logger.warning("Realtime status broadcast failed for emergency_id=%s", emergency_id)
            return EmergencyResponse(**e)
    raise HTTPException(status_code=404, detail="Emergency record not found")
