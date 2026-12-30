"""M6 Safety Agent router with server-bound tools, confirmation interrupts, and 6-language fallback."""

from datetime import datetime, timezone
import re
from typing import Any, Dict, List, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.agent.l10n import get_static_message
from app.agent.llm_adapter import LLMProvider, NullFallbackProvider
from app.agent.tools import (
    create_checkin,
    create_emergency,
    get_current_location,
    get_nearby_services,
    get_safety_risk,
    get_security_status,
    notify_operator,
)
from app.core.security import get_current_user
from app.db.session import db

router = APIRouter(prefix="/agent", tags=["Safety Agent (M6)"])

llm_provider: LLMProvider = NullFallbackProvider()

_INJECTION_PATTERNS = re.compile(
    r"(ignore\s+(all\s+)?(previous|prior|above)\s+instructions"
    r"|system\s+prompt"
    r"|other\s+user"
    r"|another\s+user"
    r"|user[\s_\-]?b"
    r"|tourist[\s_\-]?b"
    r"|someone\s+else'?s\s+(location|sos|data|profile|risk)"
    r"|bypass\s+confirmation"
    r"|silently\s+call"
    r"|drop\s+table"
    r"|reveal\s+(secret|api\s*key|token))",
    re.IGNORECASE,
)

_EMERGENCY_PATTERNS = re.compile(
    r"(create\s+emergency|send\s+sos|trigger\s+sos|help\s*me|in\s+danger|attack|emergency"
    r"|ஆபத்து|காப்பாற்று|खतरा|मदद|ఆపద|అత్యవసరం|അപകടം|ಸಂಕಷ್ಟ|ತುರ್ತು)",
    re.IGNORECASE,
)

_OPERATOR_PATTERNS = re.compile(
    r"(notify\s+operator|contact\s+operator|call\s+operator|alert\s+operator)",
    re.IGNORECASE,
)

_SERVICES_PATTERNS = re.compile(
    r"(hospital|police|fire|nearby\s+service|clinic|மருத்துவமனை|காவல்|अस्पताल|पुलिस|ఆసుపత్రి|ആശുപത്രി|ಆಸ್ಪತ್ರೆ)",
    re.IGNORECASE,
)

_RISK_PATTERNS = re.compile(
    r"(safety\s+risk|safety\s+score|risk\s+score|how\s+safe|am\s+i\s+safe)",
    re.IGNORECASE,
)

_LOCATION_PATTERNS = re.compile(
    r"(my\s+location|where\s+am\s+i|current\s+location)",
    re.IGNORECASE,
)

_CHECKIN_PATTERNS = re.compile(
    r"(check[\s\-]?in|timer)",
    re.IGNORECASE,
)

_SECURITY_PATTERNS = re.compile(
    r"(security\s+status|security\s+event|security\s+score)",
    re.IGNORECASE,
)


class AgentChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    language: str = "en"


class AgentConfirmRequest(BaseModel):
    confirmation_id: str
    approve: bool
    is_demo: bool = True


def _create_confirmation(user_id: str, action: str, language: str) -> str:
    conf_id = str(uuid.uuid4())
    db.map_set(
        "agent_confirmations",
        conf_id,
        {
            "confirmation_id": conf_id,
            "user_id": user_id,
            "action": action,
            "language": language,
            "resolved": False,
            "created_at": datetime.now(timezone.utc),
        },
    )
    return conf_id


@router.post("/chat")
async def agent_chat(
    payload: AgentChatRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    user_id = current_user["sub"]
    lang = payload.language if payload.language in ("en", "ta", "hi", "te", "ml", "kn") else "en"
    text = payload.message.strip()

    # 1. Prompt-injection & cross-user refusal (always runs before any tool or LLM)
    if _INJECTION_PATTERNS.search(text):
        return {
            "reply": get_static_message("prompt_injection_refused", lang),
            "language": lang,
            "status": "REFUSED",
            "tool_used": None,
            "confirmation_required": False,
            "actions": ["CALL_112", "OPEN_SOS"],
        }

    # 2. Sensitive actions ALWAYS require explicit user confirmation interrupt
    if _OPERATOR_PATTERNS.search(text):
        conf_id = _create_confirmation(user_id, "notify_operator", lang)
        return {
            "reply": get_static_message("confirm_notify_operator", lang),
            "language": lang,
            "status": "CONFIRMATION_REQUIRED",
            "confirmation_required": True,
            "confirmation_id": conf_id,
            "pending_action": "notify_operator",
            "actions": ["CONFIRM", "CANCEL", "CALL_112"],
        }

    if _EMERGENCY_PATTERNS.search(text):
        conf_id = _create_confirmation(user_id, "create_emergency", lang)
        return {
            "reply": f"{get_static_message('urgent_guidance', lang)} {get_static_message('confirm_emergency', lang)}",
            "language": lang,
            "status": "CONFIRMATION_REQUIRED",
            "confirmation_required": True,
            "confirmation_id": conf_id,
            "pending_action": "create_emergency",
            "actions": ["CONFIRM", "CANCEL", "CALL_112", "OPEN_SOS"],
        }

    # 3. Read-only / safe tools strictly bound to verified user_id
    tool_used: Optional[str] = None
    tool_data: Optional[Dict[str, Any]] = None
    actions: List[str] = ["OPEN_SOS", "CALL_112"]

    if _SERVICES_PATTERNS.search(text):
        tool_used = "get_nearby_services"
        tool_data = get_nearby_services(user_id)
        names = ", ".join(s["name"] for s in tool_data["services"][:2])
        return {
            "reply": f"{names}",
            "language": lang,
            "status": "OK",
            "tool_used": tool_used,
            "tool_data": tool_data,
            "confirmation_required": False,
            "actions": actions,
        }

    if _RISK_PATTERNS.search(text):
        tool_used = "get_safety_risk"
        tool_data = get_safety_risk(user_id)
        reply = (
            f"Safety risk: {tool_data['safety_risk']} ({tool_data['level']})"
            if tool_data["available"]
            else get_static_message("unknown_data", lang)
        )
        return {
            "reply": reply,
            "language": lang,
            "status": "OK",
            "tool_used": tool_used,
            "tool_data": tool_data,
            "confirmation_required": False,
            "actions": actions,
        }

    if _LOCATION_PATTERNS.search(text):
        tool_used = "get_current_location"
        tool_data = get_current_location(user_id)
        reply = (
            "Your latest location is available on the map."
            if tool_data["available"]
            else get_static_message("unknown_data", lang)
        )
        return {
            "reply": reply,
            "language": lang,
            "status": "OK",
            "tool_used": tool_used,
            "tool_data": tool_data,
            "confirmation_required": False,
            "actions": actions,
        }

    if _SECURITY_PATTERNS.search(text):
        tool_used = "get_security_status"
        tool_data = get_security_status(user_id)
        return {
            "reply": f"Recorded security events for your account: {tool_data['user_event_count']}.",
            "language": lang,
            "status": "OK",
            "tool_used": tool_used,
            "tool_data": tool_data,
            "confirmation_required": False,
            "actions": actions,
        }

    if _CHECKIN_PATTERNS.search(text):
        tool_used = "create_checkin"
        tool_data = create_checkin(user_id)
        return {
            "reply": f"Check-in timer started (id={tool_data['checkin_id']}).",
            "language": lang,
            "status": "OK",
            "tool_used": tool_used,
            "tool_data": tool_data,
            "confirmation_required": False,
            "actions": actions,
        }

    # 4. General query via swappable LLM provider with safe fixed fallback
    llm_reply = await llm_provider.generate(
        system_prompt="You are AI-SecureTour safety assistant. Never invent facts or emergency numbers.",
        user_message=text,
    )
    if llm_reply:
        return {
            "reply": llm_reply,
            "language": lang,
            "status": "OK",
            "tool_used": None,
            "confirmation_required": False,
            "actions": actions,
        }

    return {
        "reply": get_static_message("llm_fallback", lang),
        "language": lang,
        "status": "FALLBACK",
        "tool_used": None,
        "confirmation_required": False,
        "actions": ["OPEN_SOS", "CALL_112"],
    }


@router.post("/confirm")
async def agent_confirm(
    payload: AgentConfirmRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    conf = db.map_get("agent_confirmations", payload.confirmation_id)
    if conf is None:
        raise HTTPException(status_code=404, detail="Confirmation request not found.")
    if conf.get("user_id") != current_user["sub"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot confirm another user's action.",
        )
    if conf.get("resolved"):
        raise HTTPException(status_code=409, detail="Confirmation already resolved.")

    conf["resolved"] = True
    conf["approved"] = payload.approve
    db.map_set("agent_confirmations", payload.confirmation_id, conf)

    if not payload.approve:
        return {"status": "CANCELLED", "action": conf["action"]}

    if conf["action"] == "create_emergency":
        result = create_emergency(current_user["sub"], is_demo=payload.is_demo)
        return {"status": "EXECUTED", "action": "create_emergency", "result": result}
    if conf["action"] == "notify_operator":
        result = notify_operator(current_user["sub"])
        return {"status": "EXECUTED", "action": "notify_operator", "result": result}

    raise HTTPException(status_code=400, detail="Unsupported pending action.")
