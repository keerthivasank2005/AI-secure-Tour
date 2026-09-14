import numpy as np
from sklearn.ensemble import IsolationForest
import logging

logger = logging.getLogger("ai_securetour.ai.isolation_forest")


class TrajectoryAnomalyDetector:
    def __init__(self):
        self.model = IsolationForest(
            n_estimators=100,
            contamination=0.08,
            random_state=42
        )
        self._is_fitted = False
        self._fit_initial_baseline()

    def _fit_initial_baseline(self):
        np.random.seed(42)
        n_samples = 400
        normal_zone_risk = np.random.uniform(10, 35, n_samples)
        normal_is_night = np.random.choice([0, 1], p=[0.75, 0.25], size=n_samples)
        normal_speed = np.random.uniform(1.0, 15.0, n_samples)
        normal_inactivity = np.random.uniform(0, 45, n_samples)
        normal_ratio = normal_inactivity / 45.0
        normal_hour = np.random.uniform(8, 21, n_samples)

        X_train = np.column_stack([
            normal_zone_risk,
            normal_is_night,
            normal_speed,
            normal_inactivity,
            normal_ratio,
            normal_hour
        ])
        
        self.model.fit(X_train)
        self._is_fitted = True

    def detect_anomaly(self, feature_vector: list) -> dict:
        X = np.array([feature_vector])
        raw_pred = self.model.predict(X)[0]
        score = self.model.decision_function(X)[0]

        normalized_anomaly = float(np.clip(1.0 - (score + 0.3) / 0.6, 0.0, 1.0))
        is_anomaly = (raw_pred == -1) or (normalized_anomaly > 0.65)

        return {
            "is_anomaly": bool(is_anomaly),
            "anomaly_score": round(normalized_anomaly, 4),
            "raw_decision": round(float(score), 4)
        }


anomaly_detector = TrajectoryAnomalyDetector()
