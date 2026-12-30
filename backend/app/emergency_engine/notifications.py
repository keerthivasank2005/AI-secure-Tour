"""Best-effort push notification adapter (FCM-ready, non-blocking).

Safety rule: push notification failures must NEVER fail, delay, or block an SOS.
Demo/test alerts are recorded in the local outbox only and never contact real services.
"""

import logging
from datetime import datetime, timezone
from typing import Any, Dict

from app.db.session import db

logger = logging.getLogger("ai_securetour.notifications")


class PushNotifier:
    def _enqueue_outbox(self, event_type: str, emergency_id: int, status: str, is_demo: bool) -> None:
        # Never store precise coordinates, phone numbers, or auth tokens in notification payloads.
        record: Dict[str, Any] = {
            "id": db.next_id("notification"),
            "channel": "FCM",
            "event_type": event_type,
            "emergency_id": emergency_id,
            "status": status,
            "is_demo": is_demo,
            "delivery_state": "QUEUED_DRY_RUN",
            "created_at": datetime.now(timezone.utc),
        }
        db.append("notification_outbox", record)

    def notify_new_sos(self, emergency_record: Dict[str, Any]) -> None:
        try:
            self._enqueue_outbox(
                event_type="NEW_SOS",
                emergency_id=int(emergency_record["id"]),
                status=str(emergency_record["status"]),
                is_demo=bool(emergency_record.get("is_demo", False)),
            )
        except Exception:
            logger.exception("Failed to queue NEW_SOS notification (non-fatal).")

    def notify_status_change(self, emergency_record: Dict[str, Any]) -> None:
        try:
            self._enqueue_outbox(
                event_type="SOS_STATUS_UPDATED",
                emergency_id=int(emergency_record["id"]),
                status=str(emergency_record["status"]),
                is_demo=bool(emergency_record.get("is_demo", False)),
            )
        except Exception:
            logger.exception("Failed to queue SOS_STATUS_UPDATED notification (non-fatal).")


push_notifier = PushNotifier()
