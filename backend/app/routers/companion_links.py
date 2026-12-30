"""M7 Silent Companion expiring, revocable share links (token-hashed, privacy-preserving)."""

from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.core.security import get_current_user
from app.db.session import db

router = APIRouter(prefix="/companion-links", tags=["Silent Companion Links (M7)"])


class CompanionLinkCreateRequest(BaseModel):
    ttl_minutes: int = Field(default=60, ge=5, le=1440)


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _parse_dt(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, str):
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc)


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_companion_link(
    payload: CompanionLinkCreateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    raw_token = secrets.token_urlsafe(32)
    token_hash = _hash_token(raw_token)
    link_id = db.next_id("companion_link")
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=payload.ttl_minutes)

    record = {
        "id": link_id,
        "user_id": current_user["sub"],
        "token_hash": token_hash,
        "revoked_at": None,
        "expires_at": expires_at,
        "created_at": now,
    }
    db.update_record("companion_links", f"item:{link_id}", record)

    # Raw token is returned ONCE to the creator and never stored in plaintext.
    return {
        "id": link_id,
        "share_token": raw_token,
        "expires_at": expires_at,
        "ttl_minutes": payload.ttl_minutes,
    }


@router.delete("/{link_id}")
async def revoke_companion_link(
    link_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    for record_key, rec in db.records_with_keys("companion_links"):
        if rec.get("id") == link_id:
            if rec.get("user_id") != current_user["sub"]:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Only the link owner can revoke this share link.",
                )
            rec["revoked_at"] = datetime.now(timezone.utc)
            db.update_record("companion_links", record_key, rec)
            return {"id": link_id, "revoked": True}
    raise HTTPException(status_code=404, detail="Companion link not found.")


@router.get("/view/{raw_token}")
async def view_companion_status(raw_token: str):
    token_hash = _hash_token(raw_token)
    now = datetime.now(timezone.utc)

    for rec in db.records("companion_links"):
        if rec.get("token_hash") == token_hash:
            if rec.get("revoked_at") is not None:
                raise HTTPException(status_code=status.HTTP_410_GONE, detail="This share link was revoked.")
            if _parse_dt(rec.get("expires_at")) <= now:
                raise HTTPException(status_code=status.HTTP_410_GONE, detail="This share link has expired.")

            user_id = rec["user_id"]
            active_sos = any(
                e.get("user_id") == user_id and e.get("status") in {"NEW", "ACKNOWLEDGED", "RESPONDING"}
                for e in db.records("emergencies")
            )
            score_data = db.map_get("risk_scores", user_id, {})
            level = "CRITICAL" if active_sos else score_data.get("level", "SAFE")

            # Privacy-preserving summary: NO precise coordinates, email, or phone number.
            return {
                "safety_level": level,
                "is_sos_active": active_sos,
                "expires_at": rec["expires_at"],
            }
    raise HTTPException(status_code=404, detail="Invalid companion link.")
