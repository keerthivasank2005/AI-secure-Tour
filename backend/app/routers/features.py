"""M7 features: offline safety info, privacy-preserving aggregated heatmap, cached services."""

from fastapi import APIRouter, Depends

from app.agent.l10n import get_static_message
from app.core.security import get_current_user
from app.db.session import db
from app.routers.emergency import NEARBY_EMERGENCY_SERVICES

router = APIRouter(prefix="/features", tags=["Unique Features (M7)"])

OFFLINE_EMERGENCY_NUMBERS = [
    {"label": "National Emergency", "number": "112"},
    {"label": "Ambulance", "number": "108"},
    {"label": "Police", "number": "100"},
    {"label": "Fire & Rescue", "number": "101"},
]


@router.get("/offline-info")
async def get_offline_safety_info(language: str = "en"):
    return {
        "language": language if language in ("en", "ta", "hi", "te", "ml", "kn") else "en",
        "emergency_numbers": OFFLINE_EMERGENCY_NUMBERS,
        "guidance": get_static_message("urgent_guidance", language),
        "fallback_notice": get_static_message("llm_fallback", language),
        "disclaimer": (
            "AI-SecureTour is an academic prototype, not a certified emergency service."
        ),
    }


@router.get("/heatmap")
async def get_aggregated_safety_heatmap(_user=Depends(get_current_user)):
    """Aggregated zone risk view with NO individual user IDs or location tracks."""
    buckets = []
    for zone in db.records("risk_zones"):
        if not zone.get("is_active", True):
            continue
        coords = zone.get("coordinates") or []
        if not coords:
            continue
        # Rounded centroid only for aggregate heatmap display
        center_lat = round(sum(float(p[0]) for p in coords) / len(coords), 2)
        center_lon = round(sum(float(p[1]) for p in coords) / len(coords), 2)
        buckets.append(
            {
                "zone_name": zone.get("name"),
                "zone_type": zone.get("zone_type"),
                "center_lat": center_lat,
                "center_lon": center_lon,
                "intensity": round(float(zone.get("base_risk", 20)) / 100.0, 2),
            }
        )
    return {"aggregated": True, "buckets": buckets}


@router.get("/services/cached")
async def get_cached_services():
    """Cached emergency service POIs (hospitals, police, fire)."""
    return {"source": "cached_seed", "services": NEARBY_EMERGENCY_SERVICES}
