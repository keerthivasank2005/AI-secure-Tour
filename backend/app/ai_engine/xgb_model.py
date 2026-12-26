import logging
from typing import Any, Dict, List

logger = logging.getLogger("ai_securetour.ai.xgboost")

FEATURE_NAMES = [
    "base_zone_risk",
    "is_night",
    "speed",
    "inactivity_minutes",
    "inactivity_ratio",
    "hour",
]


def _score_to_level(score: float) -> str:
    if score <= 30.0:
        return "SAFE"
    if score <= 60.0:
        return "WARNING"
    if score <= 80.0:
        return "HIGH"
    return "CRITICAL"


class SafetyRiskModel:
    """Rule-first safety risk scorer with lazy-loaded shadow XGBoost model.

    xgboost/numpy are imported only on demand so backend boot and SOS never
    depend on native ML extensions.
    """

    def __init__(self) -> None:
        self.model: Any = None
        self._np: Any = None
        self._is_trained: bool = False
        self._load_failed: bool = False

    def _ensure_model(self) -> bool:
        if self._is_trained:
            return True
        if self._load_failed:
            return False

        try:
            import numpy as np
            import xgboost as xgb

            rng = np.random.default_rng(42)
            n_samples = 1200

            zone_risk = rng.uniform(5, 95, n_samples)
            is_night = rng.choice([0, 1], p=[0.6, 0.4], size=n_samples)
            speed = rng.uniform(0.0, 30.0, n_samples)
            inactivity = rng.uniform(0.0, 180.0, n_samples)
            ratio = inactivity / 45.0
            hour = rng.uniform(0.0, 24.0, n_samples)

            target_risk = (
                zone_risk * 0.55
                + (is_night * 18.0)
                + np.clip((ratio - 1.0) * 15.0, 0, 30)
                + (20.0 * (zone_risk > 60) * (inactivity > 60))
            )
            target_risk += rng.normal(0, 3.0, n_samples)
            target_risk = np.clip(target_risk, 0.0, 100.0)

            X_train = np.column_stack([zone_risk, is_night, speed, inactivity, ratio, hour])
            model = xgb.XGBRegressor(
                n_estimators=120,
                max_depth=4,
                learning_rate=0.08,
                random_state=42,
                objective="reg:squarederror",
            )
            model.fit(X_train, target_risk)

            self._np = np
            self.model = model
            self._is_trained = True
            return True
        except Exception as exc:
            self._load_failed = True
            logger.warning("XGBoost unavailable, using rule-based fallback: %s", exc)
            return False

    def _rule_score(self, feature_vector: List[float]) -> Dict[str, Any]:
        zone_risk = float(feature_vector[0]) if len(feature_vector) > 0 else 15.0
        is_night = float(feature_vector[1]) if len(feature_vector) > 1 else 0.0
        inactivity = float(feature_vector[3]) if len(feature_vector) > 3 else 0.0
        ratio = float(feature_vector[4]) if len(feature_vector) > 4 else 0.0

        raw = (
            zone_risk * 0.55
            + (18.0 if is_night >= 1.0 else 0.0)
            + max(0.0, min(30.0, (ratio - 1.0) * 15.0))
            + (20.0 if (zone_risk > 60.0 and inactivity > 60.0) else 0.0)
        )
        score = round(max(0.0, min(100.0, raw)), 1)
        return {
            "safety_risk_score": score,
            "level": _score_to_level(score),
            "is_critical": score > 80.0,
            "mode": "rule_baseline",
        }

    def predict_risk_score(self, feature_vector: List[float]) -> Dict[str, Any]:
        if not self._ensure_model():
            return self._rule_score(feature_vector)

        try:
            X = self._np.array([feature_vector])
            raw_score = float(self.model.predict(X)[0])
            score = round(max(0.0, min(100.0, raw_score)), 1)
            return {
                "safety_risk_score": score,
                "level": _score_to_level(score),
                "is_critical": score > 80.0,
                "mode": "xgboost",
            }
        except Exception as exc:
            logger.warning("XGBoost inference failed, using rule-based fallback: %s", exc)
            return self._rule_score(feature_vector)


risk_model = SafetyRiskModel()
