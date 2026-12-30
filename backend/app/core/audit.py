"""Immutable append-only audit log helper for operator/admin access to tourist data."""

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from app.db.session import db


def record_audit_event(
    actor: Dict[str, Any],
    action: str,
    target_table: str,
    target_id: Optional[str] = None,
    reason: Optional[str] = None,
) -> Dict[str, Any]:
    """Append an audit log entry. Never include coordinates, tokens, or PII in reason."""
    entry = {
        "id": db.next_id("audit_log"),
        "actor_id": actor.get("sub"),
        "actor_role": actor.get("role", "UNKNOWN"),
        "action": action,
        "target_table": target_table,
        "target_id": str(target_id) if target_id is not None else None,
        "reason": reason,
        "occurred_at": datetime.now(timezone.utc),
    }
    db.append("audit_logs", entry)
    return entry
