from typing import Dict, Any, List
from datetime import datetime, timezone, timedelta
import logging

logger = logging.getLogger("ai_securetour.security.risk")


class SecurityRiskEngine:
    def calculate_score(
        self,
        failed_logins: int = 0,
        request_rate_per_min: float = 12.0,
        honeytoken_hits: int = 0,
        is_unknown_device: bool = False,
        is_ip_anomaly: bool = False
    ) -> Dict[str, Any]:
        risk = 5.0

        if failed_logins > 0:
            risk += min(50.0, failed_logins * 15.0)

        if request_rate_per_min > 80.0:
            burst_factor = min(40.0, (request_rate_per_min - 80.0) * 0.4)
            risk += burst_factor

        if honeytoken_hits > 0:
            risk += 75.0

        if is_unknown_device:
            risk += 15.0
        if is_ip_anomaly:
            risk += 25.0

        score = float(min(100.0, max(0.0, round(risk, 1))))

        if score <= 30.0:
            level = "LOW"
        elif score <= 60.0:
            level = "MEDIUM"
        elif score <= 80.0:
            level = "HIGH"
        else:
            level = "CRITICAL"

        return {
            "security_risk_score": score,
            "level": level,
            "is_threat_active": score > 60.0,
            "failed_logins": failed_logins,
            "request_rate": request_rate_per_min,
            "honeytoken_hits": honeytoken_hits,
            "is_unknown_device": is_unknown_device
        }


security_risk_engine = SecurityRiskEngine()
