from typing import Dict, Any
import logging

logger = logging.getLogger("ai_securetour.trust.emergency_trust")


class EmergencyTrustEngine:
    def compute_emergency_trust(
        self,
        safety_risk: float,
        security_risk: float,
        gps_integrity: float,
        device_trust: float
    ) -> Dict[str, Any]:
        clean_security_factor = 100.0 - security_risk
        
        composite = (
            (gps_integrity * 0.35) +
            (device_trust * 0.25) +
            (clean_security_factor * 0.25) +
            (safety_risk * 0.15)
        )
        
        trust_score = round(max(10.0, min(100.0, composite)), 1)
        
        if trust_score >= 65.0 and gps_integrity >= 50.0 and security_risk < 70.0:
            trust_level = "HIGH_CONFIDENCE"
            guidance = "Immediate Priority Dispatch: Signals verified authentic."
        else:
            trust_level = "VERIFICATION_REQUIRED"
            guidance = "Dispatch with Operator Audio/Visual Confirmation: Location or Device anomaly detected."

        return {
            "emergency_trust_score": trust_score,
            "trust_level": trust_level,
            "safety_risk": safety_risk,
            "security_risk": security_risk,
            "gps_integrity": gps_integrity,
            "device_trust": device_trust,
            "guidance": guidance
        }


emergency_trust_engine = EmergencyTrustEngine()
