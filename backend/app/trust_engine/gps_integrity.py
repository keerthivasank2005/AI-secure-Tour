from typing import Dict, Any, Optional
from datetime import datetime, timezone
import math
from app.ai_engine.features import haversine_distance_meters
from app.core.config import settings
from app.db.session import db
import logging

logger = logging.getLogger("ai_securetour.trust.gps_integrity")


class GPSIntegrityEngine:
    def evaluate_telemetry(
        self,
        user_id: str,
        current_lat: float,
        current_lon: float,
        current_time: Optional[datetime] = None,
        is_mock: bool = False,
        reported_speed: float = 0.0,
        accuracy: float = 5.0,
        record_history: bool = True
    ) -> Dict[str, Any]:
        if not current_time:
            current_time = datetime.now(timezone.utc)

        integrity_score = 98.0
        anomaly_detected = None
        calc_speed_kmh = reported_speed
        distance_jump = 0.0
        delta_seconds = 0.0

        if is_mock:
            integrity_score -= 50.0
            anomaly_detected = "MOCK_PROVIDER"

        user_loc_history = db.map_get("locations", user_id, [])
        if user_loc_history:
            prev = user_loc_history[-1]
            prev_lat = prev["latitude"]
            prev_lon = prev["longitude"]
            prev_time = prev.get("recorded_at", current_time)

            distance_jump = haversine_distance_meters(prev_lat, prev_lon, current_lat, current_lon)
            delta_seconds = max(1.0, (current_time - prev_time).total_seconds())
            
            calc_speed_kmh = (distance_jump / delta_seconds) * 3.6

            if calc_speed_kmh > settings.TELEPORTATION_MAX_SPEED_KMH and distance_jump > 1000:
                integrity_score = max(10.0, integrity_score - 70.0)
                anomaly_detected = "TELEPORTATION"
                logger.warning(f"GPS Teleportation detected for user {user_id}: {round(calc_speed_kmh, 1)} km/h jump!")

            elif calc_speed_kmh > settings.MAX_VEHICLE_SPEED_KMH:
                integrity_score = max(35.0, integrity_score - 40.0)
                anomaly_detected = "SPEED_VIOLATION"

        if anomaly_detected:
            db.append("gps_anomalies", {
                "user_id": user_id,
                "anomaly_type": anomaly_detected,
                "speed_calculated": round(calc_speed_kmh, 1),
                "distance_jump_meters": round(distance_jump, 1),
                "time_delta_seconds": round(delta_seconds, 1),
                "confidence": 95.0,
                "detected_at": current_time
            })

        if record_history:
            user_history = db.map_get("locations", user_id, [])
            user_history.append({
                "latitude": current_lat,
                "longitude": current_lon,
                "speed": reported_speed,
                "accuracy": accuracy,
                "is_mock": is_mock,
                "recorded_at": current_time
            })
            db.map_set("locations", user_id, user_history)

        is_valid = integrity_score >= 50.0
        recommendation = "GPS Signal Verified High Integrity" if is_valid else f"GPS Trust Low ({anomaly_detected} flagged) - Verification Recommended"

        return {
            "is_valid": is_valid,
            "integrity_score": round(max(5.0, min(100.0, integrity_score)), 1),
            "anomaly_detected": anomaly_detected,
            "calculated_speed_kmh": round(calc_speed_kmh, 1),
            "distance_jump_meters": round(distance_jump, 1),
            "time_delta_seconds": round(delta_seconds, 1),
            "recommendation": recommendation
        }


gps_integrity_engine = GPSIntegrityEngine()
