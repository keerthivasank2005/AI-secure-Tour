"""Geofence point-in-polygon matching and zone transition detection.

Matches PostGIS ST_Contains semantics for in-memory/local tests when PostGIS is
not directly attached. Production deployments evaluate zones via PostGIS GIST
indexes (see database/migrations/20261227000100_m1_typed_schema_and_rls.sql).
"""

from typing import Any, Dict, List, Set


def point_in_polygon(lat: float, lon: float, polygon: List[List[float]]) -> bool:
    """Ray-casting point-in-polygon check.

    `polygon` is a list of `[lat, lon]` vertices (matching existing `risk_zones`
    format in the backend).
    """
    if len(polygon) < 3:
        return False

    inside = False
    j = len(polygon) - 1
    for i in range(len(polygon)):
        lat_i, lon_i = float(polygon[i][0]), float(polygon[i][1])
        lat_j, lon_j = float(polygon[j][0]), float(polygon[j][1])

        intersects = ((lon_i > lon) != (lon_j > lon)) and (
            lat < (lat_j - lat_i) * (lon - lon_i) / ((lon_j - lon_i) or 1e-12) + lat_i
        )
        if intersects:
            inside = not inside
        j = i
    return inside


def find_containing_zones(
    lat: float, lon: float, zones: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    matched: List[Dict[str, Any]] = []
    for zone in zones:
        if not zone.get("is_active", True):
            continue
        coords = zone.get("coordinates") or []
        if point_in_polygon(lat, lon, coords):
            matched.append(zone)
    return matched


def compute_zone_transitions(
    previous_zone_ids: Set[str], current_zones: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """Return ENTER and EXIT events between previous and current zone sets."""
    current_by_id = {str(z.get("id", z.get("name"))): z for z in current_zones}
    current_ids = set(current_by_id.keys())

    events: List[Dict[str, Any]] = []
    for zid in sorted(current_ids - previous_zone_ids):
        z = current_by_id[zid]
        events.append(
            {
                "zone_id": zid,
                "zone_name": z.get("name", "Unknown Zone"),
                "zone_type": z.get("zone_type", "WARNING"),
                "event_type": "ENTER",
            }
        )
    for zid in sorted(previous_zone_ids - current_ids):
        events.append(
            {
                "zone_id": zid,
                "zone_name": zid,
                "zone_type": None,
                "event_type": "EXIT",
            }
        )
    return events
