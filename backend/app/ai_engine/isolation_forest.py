import logging
from typing import Any, Dict, List

logger = logging.getLogger("ai_securetour.ai.isolation_forest")


class TrajectoryAnomalyDetector:
    """Lazy-loaded Isolation Forest detector with pure-Python fallback.

    ML libraries (numpy, scikit-learn) are imported only when detect_anomaly is
    first called so the API and SOS path never fail at startup.
    """

    def __init__(self) -> None:
        self.model: Any = None
        self._np: Any = None
        self._is_fitted: bool = False
        self._load_failed: bool = False

    def _ensure_model(self) -> bool:
        if self._is_fitted:
            return True
        if self._load_failed:
            return False

        try:
            import numpy as np
            from sklearn.ensemble import IsolationForest

            model = IsolationForest(
                n_estimators=100,
                contamination=0.08,
                random_state=42,
            )
            rng = np.random.default_rng(42)
            n_samples = 400
            normal_zone_risk = rng.uniform(10, 35, n_samples)
            normal_is_night = rng.choice([0, 1], p=[0.75, 0.25], size=n_samples)
            normal_speed = rng.uniform(1.0, 15.0, n_samples)
            normal_inactivity = rng.uniform(0, 45, n_samples)
            normal_ratio = normal_inactivity / 45.0
            normal_hour = rng.uniform(8, 21, n_samples)

            X_train = np.column_stack([
                normal_zone_risk,
                normal_is_night,
                normal_speed,
                normal_inactivity,
                normal_ratio,
                normal_hour,
            ])
            model.fit(X_train)

            self._np = np
            self.model = model
            self._is_fitted = True
            return True
        except Exception as exc:
            self._load_failed = True
            logger.warning("IsolationForest unavailable, using rule fallback: %s", exc)
            return False

    def _rule_fallback(self, feature_vector: List[float]) -> Dict[str, Any]:
        zone_risk = float(feature_vector[0]) if len(feature_vector) > 0 else 20.0
        is_night = float(feature_vector[1]) if len(feature_vector) > 1 else 0.0
        inactivity = float(feature_vector[3]) if len(feature_vector) > 3 else 0.0

        score = (
            min(1.0, zone_risk / 100.0) * 0.45
            + (0.2 if is_night >= 1.0 else 0.0)
            + min(1.0, inactivity / 180.0) * 0.35
        )
        normalized = round(max(0.0, min(1.0, score)), 4)
        return {
            "is_anomaly": normalized > 0.65,
            "anomaly_score": normalized,
            "raw_decision": round(0.3 - normalized * 0.6, 4),
            "mode": "rule_fallback",
        }

    def detect_anomaly(self, feature_vector: List[float]) -> Dict[str, Any]:
        if not self._ensure_model():
            return self._rule_fallback(feature_vector)

        try:
            X = self._np.array([feature_vector])
            raw_pred = self.model.predict(X)[0]
            score = self.model.decision_function(X)[0]
            normalized_anomaly = float(self._np.clip(1.0 - (score + 0.3) / 0.6, 0.0, 1.0))
            is_anomaly = (raw_pred == -1) or (normalized_anomaly > 0.65)
            return {
                "is_anomaly": bool(is_anomaly),
                "anomaly_score": round(normalized_anomaly, 4),
                "raw_decision": round(float(score), 4),
                "mode": "isolation_forest",
            }
        except Exception as exc:
            logger.warning("IsolationForest inference failed, using rule fallback: %s", exc)
            return self._rule_fallback(feature_vector)


anomaly_detector = TrajectoryAnomalyDetector()
