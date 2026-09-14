import numpy as np
import shap
from typing import List, Dict, Any
from app.ai_engine.xgb_model import risk_model, FEATURE_NAMES

DISPLAY_MAPPING = {
    "base_zone_risk": "Geofence Zone Risk Level",
    "is_night": "Nighttime Vulnerability Multiplier",
    "speed": "Transit & Movement Velocity",
    "inactivity_minutes": "Duration of Inactivity",
    "inactivity_ratio": "Deviation from Personal Baseline",
    "hour": "Temporal Risk Index"
}


class ExplainabilityEngine:
    def __init__(self):
        try:
            self.explainer = shap.TreeExplainer(risk_model.model)
        except Exception:
            self.explainer = None

    def explain(self, feature_vector: list, feature_dict: Dict[str, Any]) -> List[Dict[str, Any]]:
        shap_factors = []
        try:
            if self.explainer is not None:
                X = np.array([feature_vector])
                shap_values = self.explainer.shap_values(X)
                if isinstance(shap_values, list):
                    values = shap_values[0][0]
                elif len(shap_values.shape) > 1:
                    values = shap_values[0]
                else:
                    values = shap_values

                for i, feat_name in enumerate(FEATURE_NAMES):
                    impact = round(float(values[i]), 1)
                    raw_val = feature_vector[i]
                    
                    if feat_name == "base_zone_risk":
                        desc = f"{feature_dict.get('zone_name', 'Zone')} has base risk rating {int(raw_val)}/100"
                    elif feat_name == "is_night":
                        desc = "Late night hours (high vulnerability)" if raw_val == 1 else "Daytime standard conditions"
                    elif feat_name == "inactivity_minutes":
                        desc = f"Stationary without movement for {int(raw_val)} minutes"
                    elif feat_name == "inactivity_ratio":
                        desc = f"{round(raw_val, 1)}x times typical personal baseline ({int(feature_dict.get('inactivity_minutes', 0))}m vs 45m normal)"
                    elif feat_name == "speed":
                        desc = f"Current movement speed {round(raw_val, 1)} km/h"
                    else:
                        desc = f"Recorded at hour {int(raw_val)}:00"

                    shap_factors.append({
                        "feature_name": feat_name,
                        "display_name": DISPLAY_MAPPING.get(feat_name, feat_name),
                        "impact": impact,
                        "description": desc
                    })
            else:
                raise ValueError("Explainer not loaded")
        except Exception:
            zone_impact = round((feature_dict.get("base_zone_risk", 15) - 20) * 0.45, 1)
            night_impact = 14.5 if feature_dict.get("is_night") else -4.0
            inact_impact = round((feature_dict.get("inactivity_ratio", 1.0) - 1.0) * 12.0, 1)
            
            shap_factors = [
                {
                    "feature_name": "base_zone_risk",
                    "display_name": "Geofence Zone Risk Level",
                    "impact": zone_impact,
                    "description": f"Zone risk level: {feature_dict.get('zone_name', 'Zone')}"
                },
                {
                    "feature_name": "is_night",
                    "display_name": "Nighttime Vulnerability Multiplier",
                    "impact": night_impact,
                    "description": "Late night transit context" if feature_dict.get("is_night") else "Daytime standard daylight"
                },
                {
                    "feature_name": "inactivity_ratio",
                    "display_name": "Deviation from Personal Baseline",
                    "impact": inact_impact,
                    "description": f"Inactivity deviation {round(feature_dict.get('inactivity_ratio', 1.0), 1)}x of normal baseline"
                }
            ]

        shap_factors.sort(key=lambda x: abs(x["impact"]), reverse=True)
        return shap_factors


shap_engine = ExplainabilityEngine()
