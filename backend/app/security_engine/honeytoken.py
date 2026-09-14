from typing import Dict, Any, List
from datetime import datetime, timezone
import logging
from app.db.session import db

logger = logging.getLogger("ai_securetour.security.honeytoken")


class HoneytokenManager:
    def __init__(self):
        self.trap_endpoints = [
            "/api/v1/security/internal-debug-keys",
            "/api/v1/admin/export-database-raw",
            "/api/v1/auth/master-override-key"
        ]

    def record_trigger(
        self,
        endpoint: str,
        client_ip: str,
        user_agent: str = "Unknown",
        headers: Dict[str, str] = None,
        body: str = ""
    ) -> Dict[str, Any]:
        timestamp = datetime.now(timezone.utc)
        
        hit_record = {
            "endpoint": endpoint,
            "client_ip": client_ip,
            "user_agent": user_agent,
            "headers": headers or {},
            "body": body,
            "triggered_at": timestamp
        }
        db.honeytoken_hits.append(hit_record)

        db._security_id_seq += 1
        sec_event = {
            "id": db._security_id_seq,
            "user_id": None,
            "ip_address": client_ip,
            "event_type": "HONEYTOKEN_TRIGGERED",
            "severity": "CRITICAL",
            "details": {
                "endpoint": endpoint,
                "user_agent": user_agent,
                "message": f"Unauthorized access to decoy honeytoken endpoint '{endpoint}'"
            },
            "created_at": timestamp
        }
        db.security_events.append(sec_event)
        
        logger.critical(f"🚨 HONEYTOKEN TRIGGERED from IP {client_ip} on endpoint {endpoint}!")

        return {
            "status": "alert_generated",
            "severity": "CRITICAL",
            "action_taken": "IP_FLAGGED_AND_SOC_ALERTED",
            "timestamp": timestamp
        }


honeytoken_manager = HoneytokenManager()
