from typing import Dict, Any
from datetime import datetime, timezone
from app.db.session import db


class DeviceTrustEngine:
    def evaluate_device(
        self,
        user_id: str,
        device_fingerprint: str,
        client_ip: str,
        device_name: str = "Client Device"
    ) -> Dict[str, Any]:
        known_device = db.map_get("devices", device_fingerprint)
        
        if known_device is None:
            is_known = False
            trust_score = 70.0
            known_device = {
                "user_id": user_id,
                "device_fingerprint": device_fingerprint,
                "device_name": device_name,
                "trust_score": trust_score,
                "is_known": True,
                "is_suspicious": False,
                "last_seen_ip": client_ip,
                "last_seen_at": datetime.now(timezone.utc)
            }
            db.map_set("devices", device_fingerprint, known_device)
        else:
            is_known = True
            trust_score = known_device.get("trust_score", 95.0)
            if known_device.get("last_seen_ip") != client_ip:
                trust_score = max(50.0, trust_score - 10.0)
            known_device["last_seen_at"] = datetime.now(timezone.utc)
            known_device["last_seen_ip"] = client_ip
            db.map_set("devices", device_fingerprint, known_device)

        return {
            "device_fingerprint": device_fingerprint,
            "device_trust_score": round(trust_score, 1),
            "is_known": is_known,
            "is_suspicious": trust_score < 60.0
        }


device_trust_engine = DeviceTrustEngine()
