import logging
from typing import Any, Dict, List

from app.ai_engine.xgb_model import FEATURE_NAMES, risk_model

logger = logging.getLogger("ai_securetour.ai.shap")

DISPLAY_MAPPING = {
    "base_zone_risk": "Geofence Zone Risk Level",
    "is_night": "Nighttime Vulnerability Multiplier",
    "speed": "Transit & Movement Velocity",
    "inactivity_minutes": "Duration of Inactivity",
    "inactivity_ratio": "Deviation from Personal Baseline",
    "hour": "Temporal Risk Index",
}


class ExplainabilityEngine:
    """Lazy-loaded SHAP explainer with pure-Python rule explanation fallback.

    On Windows environments where Application Control blocks SHAP's native
    `_cutils` extension, explanations fall back cleanly to transparent rules.
    """

    def __init__(self) -> None:
        self.explainer: Any = None
        self._np: Any = None
        self._load_attempted: bool = False

    def _ensure_explainer(self) -> bool:
        if self.explainer is not None:
            return True
        if self._load_attempted:
            return False

        self._load_attempted = True
        try:
            if not risk_model._ensure_model():
                return False
            import numpy as np
            import shap

            self._np = np
            self.explainer = shap.TreeExplainer(risk_model.model)
            return True
        except Exception as exc:
            logger.warning("SHAP unavailable, using transparent rule explanations: %s", exc)
            self.explainer = None
            return False

    def _rule_explain(
        self, feature_vector: List[float], feature_dict: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        base_zone_risk = feature_dict.get(
            "base_zone_risk", feature_vector[0] if len(feature_vector) > 0 else 15.0
        )
        is_night = feature_dict.get(
            "is_night", feature_vector[1] if len(feature_vector) > 1 else 0
        )
        inactivity_ratio = feature_dict.get(
            "inactivity_ratio", feature_vector[4] if len(feature_vector) > 4 else 1.0
        )

        zone_impact = round((float(base_zone_risk) - 20.0) * 0.45, 1)
        night_impact = 14.5 if is_night else -4.0
        inact_impact = round((float(inactivity_ratio) - 1.0) * 12.0, 1)

        factors = [
            {
                "feature_name": "base_zone_risk",
                "display_name": DISPLAY_MAPPING["base_zone_risk"],
                "impact": zone_impact,
                "description": f"Zone risk level: {feature_dict.get('zone_name', 'Zone')}",
            },
            {
                "feature_name": "is_night",
                "display_name": DISPLAY_MAPPING["is_night"],
                "impact": night_impact,
                "description": (
                    "Late night transit context" if is_night else "Daytime standard daylight"
                ),
            },
            {
                "feature_name": "inactivity_ratio",
                "display_name": DISPLAY_MAPPING["inactivity_ratio"],
                "impact": inact_impact,
                "description": f"Inactivity deviation {round(float(inactivity_ratio), 1)}x of normal baseline",
            },
        ]
        factors.sort(key=lambda x: abs(x["impact"]), reverse=True)
        return factors

    def explain(
        self, feature_vector: List[float], feature_dict: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        if not self._ensure_explainer():
            return self._rule_explain(feature_vector, feature_dict)

        try:
            X = self._np.array([feature_vector])
            shap_values = self.explainer.shap_values(X)
            if isinstance(shap_values, list):
                values = shap_values[0][0]
            elif len(shap_values.shape) > 1:
                values = shap_values[0]
            else:
                values = shap_values

            shap_factors = []
            for i, feat_name in enumerate(FEATURE_NAMES):
                impact = round(float(values[i]), 1)
                raw_val = feature_vector[i]

                if feat_name == "base_zone_risk":
                    desc = f"{feature_dict.get('zone_name', 'Zone')} has base risk rating {int(raw_val)}/100"
                elif feat_name == "is_night":
                    desc = (
                        "Late night hours (high vulnerability)"
                        if raw_val == 1
                        else "Daytime standard conditions"
                    )
                elif feat_name == "inactivity_minutes":
                    desc = f"Stationary without movement for {int(raw_val)} minutes"
                elif feat_name == "inactivity_ratio":
                    desc = (
                        f"{round(raw_val, 1)}x times typical personal baseline "
                        f"({int(feature_dict.get('inactivity_minutes', 0))}m vs 45m normal)"
                    )
                elif feat_name == "speed":
                    desc = f"Current movement speed {round(raw_val, 1)} km/h"
                else:
                    desc = f"Recorded at hour {int(raw_val)}:00"

                shap_factors.append(
                    {
                        "feature_name": feat_name,
                        "display_name": DISPLAY_MAPPING.get(feat_name, feat_name),
                        "impact": impact,
                        "description": desc,
                    }
                )

            shap_factors.sort(key=lambda x: abs(x["impact"]), reverse=True)
            return shap_factors
        except Exception as exc:
            logger.warning("SHAP explain failed, using rule fallback: %s", exc)
            return self._rule_explain(feature_vector, feature_dict)


shap_engine = ExplainabilityEngine()
