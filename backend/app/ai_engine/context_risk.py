from typing import Dict, Any, Optional
from datetime import datetime, timezone


class LocalRiskContextEvaluator:
    @staticmethod
    def evaluate_context(
        base_zone_risk: float,
        timestamp: Optional[datetime] = None,
        active_alerts: Optional[str] = None
    ) -> Dict[str, Any]:
        if not timestamp:
            timestamp = datetime.now(timezone.utc)

        hour = timestamp.hour
        if hour >= 23 or hour <= 4:
            time_factor = 1.6
            time_description = "Late Night (Peak Vulnerability Window 23:00 - 04:00)"
        elif hour >= 20 or hour == 5:
            time_factor = 1.3
            time_description = "Evening/Twilight Reduced Visibility"
        else:
            time_factor = 1.0
            time_description = "Standard Daylight Hours"

        alert_penalty = 0.0
        if active_alerts:
            alert_penalty = 12.0

        contextual_risk = min(100.0, (base_zone_risk * time_factor) + alert_penalty)

        return {
            "base_zone_risk": base_zone_risk,
            "time_factor": time_factor,
            "time_description": time_description,
            "alert_penalty": alert_penalty,
            "active_alerts": active_alerts,
            "contextual_risk_score": round(contextual_risk, 1)
        }


context_evaluator = LocalRiskContextEvaluator()
