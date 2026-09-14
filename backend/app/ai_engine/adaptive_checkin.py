from typing import Dict, Any, Optional
from datetime import datetime, timezone
import logging

logger = logging.getLogger("ai_securetour.ai.adaptive_checkin")


class AdaptiveCheckinEngine:
    def __init__(self):
        self.user_baselines: Dict[str, float] = {}

    def get_user_baseline(self, user_id: str) -> float:
        return self.user_baselines.get(user_id, 45.0)

    def update_user_baseline(self, user_id: str, new_duration: float):
        current = self.get_user_baseline(user_id)
        self.user_baselines[user_id] = round(0.8 * current + 0.2 * new_duration, 1)

    def evaluate_checkin_need(
        self,
        user_id: str,
        current_inactivity_minutes: float,
        zone_type: str = "LOW_RISK",
        current_risk_score: float = 20.0
    ) -> Dict[str, Any]:
        baseline = self.get_user_baseline(user_id)
        
        if zone_type in ["HIGH_RISK", "CRITICAL_DANGER"]:
            threshold_ratio = 1.3
        elif zone_type == "WARNING":
            threshold_ratio = 1.6
        else:
            threshold_ratio = 2.2

        trigger_threshold = baseline * threshold_ratio
        should_prompt = current_inactivity_minutes >= trigger_threshold
        is_overdue = current_inactivity_minutes >= (trigger_threshold * 1.5)

        return {
            "user_id": user_id,
            "baseline_minutes": baseline,
            "current_inactivity_minutes": current_inactivity_minutes,
            "trigger_threshold_minutes": round(trigger_threshold, 1),
            "should_prompt_checkin": should_prompt,
            "is_overdue": is_overdue,
            "suggested_action": "ESCALATE_TO_PANIC_UI" if is_overdue and current_risk_score > 60 else (
                "PROMPT_CHECKIN" if should_prompt else "NORMAL"
            ),
            "prompt_message": (
                f"We noticed you've been stationary for {int(current_inactivity_minutes)} mins "
                f"(normal baseline: {int(baseline)} mins). Please confirm your safety."
                if should_prompt else "Status normal"
            )
        }


adaptive_checkin_engine = AdaptiveCheckinEngine()
