import numpy as np
import xgboost as xgb
import logging

logger = logging.getLogger("ai_securetour.ai.xgboost")

FEATURE_NAMES = [
    "base_zone_risk",
    "is_night",
    "speed",
    "inactivity_minutes",
    "inactivity_ratio",
    "hour"
]


class SafetyRiskModel:
    def __init__(self):
        self.model = xgb.XGBRegressor(
            n_estimators=120,
            max_depth=4,
            learning_rate=0.08,
            random_state=42,
            objective="reg:squarederror"
        )
        self._is_trained = False
        self._train_initial_model()

    def _train_initial_model(self):
        np.random.seed(42)
        n_samples = 1200

        zone_risk = np.random.uniform(5, 95, n_samples)
        is_night = np.random.choice([0, 1], p=[0.6, 0.4], size=n_samples)
        speed = np.random.uniform(0.0, 30.0, n_samples)
        inactivity = np.random.uniform(0.0, 180.0, n_samples)
        ratio = inactivity / 45.0
        hour = np.random.uniform(0.0, 24.0, n_samples)

        target_risk = (
            zone_risk * 0.55 +
            (is_night * 18.0) +
            np.clip((ratio - 1.0) * 15.0, 0, 30) +
            (20.0 * (zone_risk > 60) * (inactivity > 60))
        )
        target_risk += np.random.normal(0, 3.0, n_samples)
        target_risk = np.clip(target_risk, 0.0, 100.0)

        X_train = np.column_stack([zone_risk, is_night, speed, inactivity, ratio, hour])
        self.model.fit(X_train, target_risk)
        self._is_trained = True

    def predict_risk_score(self, feature_vector: list) -> dict:
        X = np.array([feature_vector])
        raw_score = float(self.model.predict(X)[0])
        score = float(np.clip(round(raw_score, 1), 0.0, 100.0))

        if score <= 30.0:
            level = "SAFE"
        elif score <= 60.0:
            level = "WARNING"
        elif score <= 80.0:
            level = "HIGH"
        else:
            level = "CRITICAL"

        return {
            "safety_risk_score": score,
            "level": level,
            "is_critical": score > 80.0
        }


risk_model = SafetyRiskModel()
