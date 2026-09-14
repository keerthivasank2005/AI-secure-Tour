from typing import Dict, List, Any, Tuple, Optional
from datetime import datetime, timezone
import math


def point_in_polygon(point: Tuple[float, float], polygon: List[List[float]]) -> bool:
    x, y = point
    n = len(polygon)
    inside = False
    
    p1x, p1y = polygon[0]
    for i in range(n + 1):
        p2x, p2y = polygon[i % n]
        if y > min(p1y, p2y):
            if y <= max(p1y, p2y):
                if x <= max(p1x, p2x):
                    if p1y != p2y:
                        xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                    if p1x == p2x or x <= xinters:
                        inside = not inside
        p1x, p1y = p2x, p2y

    return inside


def haversine_distance_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371000.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = math.sin(delta_phi / 2.0) ** 2 + \
        math.cos(phi1) * math.cos(phi2) * \
        math.sin(delta_lambda / 2.0) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c


class FeatureExtractor:
    @staticmethod
    def extract_features(
        latitude: float,
        longitude: float,
        speed: float,
        timestamp: Optional[datetime] = None,
        inactivity_minutes: float = 0.0,
        baseline_inactivity_minutes: float = 45.0,
        risk_zones: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        if not timestamp:
            timestamp = datetime.now(timezone.utc)
            
        hour = timestamp.hour
        is_night = 1 if (hour >= 21 or hour <= 5) else 0
        night_weight = 1.6 if is_night else 1.0

        matched_zone = None
        base_zone_risk = 15.0
        zone_type = "LOW_RISK"
        zone_name = "Standard Urban Corridor"

        if risk_zones:
            for zone in risk_zones:
                poly = zone.get("coordinates", [])
                if poly and point_in_polygon((latitude, longitude), poly):
                    matched_zone = zone
                    base_zone_risk = float(zone.get("base_risk", 20))
                    zone_type = zone.get("zone_type", "WARNING")
                    zone_name = zone.get("name", "Risk Zone")
                    break

        inactivity_ratio = inactivity_minutes / max(baseline_inactivity_minutes, 10.0)

        feature_vector = [
            float(base_zone_risk),
            float(is_night),
            float(speed),
            float(inactivity_minutes),
            float(inactivity_ratio),
            float(hour)
        ]

        return {
            "feature_vector": feature_vector,
            "base_zone_risk": base_zone_risk,
            "is_night": is_night,
            "night_weight": night_weight,
            "speed": speed,
            "inactivity_minutes": inactivity_minutes,
            "inactivity_ratio": inactivity_ratio,
            "zone_type": zone_type,
            "zone_name": zone_name,
            "matched_zone": matched_zone
        }
