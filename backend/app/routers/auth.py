from fastapi import APIRouter, HTTPException, status, Request
from typing import Dict, Any
from datetime import datetime, timezone
import uuid

from app.models.schemas import UserRegister, UserLogin, TokenResponse, UserProfile
from app.core.security import verify_password, get_password_hash, create_access_token, get_current_user
from app.security_engine.abuse_detector import abuse_detector
from app.security_engine.device_trust import device_trust_engine
from app.db.session import db

router = APIRouter(prefix="/auth", tags=["Authentication & MFA"])


@router.post("/register", response_model=TokenResponse)
async def register_user(payload: UserRegister, request: Request):
    for profile in db.profiles.values():
        if profile["email"].lower() == payload.email.lower():
            raise HTTPException(status_code=400, detail="User with this email already exists")

    user_id = f"user-{uuid.uuid4().hex[:8]}"
    client_ip = request.client.host if request.client else "127.0.0.1"

    new_user = {
        "id": user_id,
        "email": payload.email.lower(),
        "password_hash": get_password_hash(payload.password),
        "full_name": payload.full_name,
        "phone": payload.phone,
        "role": payload.role,
        "preferred_language": payload.preferred_language,
        "is_mfa_enabled": False,
        "created_at": datetime.now(timezone.utc)
    }
    db.profiles[user_id] = new_user

    device_trust_engine.evaluate_device(user_id, "default-device-fp", client_ip, "Primary Device")

    token = create_access_token({"sub": user_id, "email": new_user["email"], "role": new_user["role"]})

    return TokenResponse(
        access_token=token,
        user_id=user_id,
        email=new_user["email"],
        full_name=new_user["full_name"],
        role=new_user["role"],
        preferred_language=new_user["preferred_language"],
        mfa_required=False
    )


@router.post("/login", response_model=TokenResponse)
async def login_user(payload: UserLogin, request: Request):
    client_ip = request.client.host if request.client else "127.0.0.1"
    
    failed_count = abuse_detector.get_failed_count(client_ip)
    if failed_count >= 5:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed login attempts. Temporarily rate-limited."
        )

    user_record = None
    for profile in db.profiles.values():
        if profile["email"].lower() == payload.email.lower():
            user_record = profile
            break

    if not user_record or not verify_password(payload.password, user_record["password_hash"]):
        abuse_detector.record_failed_login(client_ip)
        db._security_id_seq += 1
        db.security_events.append({
            "id": db._security_id_seq,
            "user_id": user_record["id"] if user_record else None,
            "ip_address": client_ip,
            "event_type": "FAILED_LOGIN_ATTEMPT",
            "severity": "MEDIUM" if failed_count < 3 else "HIGH",
            "details": {"attempted_email": payload.email, "failed_count": failed_count + 1},
            "created_at": datetime.now(timezone.utc)
        })
        raise HTTPException(status_code=401, detail="Invalid email or password credentials")

    abuse_detector.clear_failed_logins(client_ip)
    
    device_fp = payload.device_fingerprint or "default-device-fp"
    device_trust_engine.evaluate_device(user_record["id"], device_fp, client_ip, payload.device_name)

    token = create_access_token({
        "sub": user_record["id"],
        "email": user_record["email"],
        "role": user_record["role"]
    })

    return TokenResponse(
        access_token=token,
        user_id=user_record["id"],
        email=user_record["email"],
        full_name=user_record["full_name"],
        role=user_record["role"],
        preferred_language=user_record.get("preferred_language", "en"),
        mfa_required=user_record.get("is_mfa_enabled", False)
    )
