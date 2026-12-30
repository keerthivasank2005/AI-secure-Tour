"""Transparent weighted rule-based Safety Risk scorer (M4 default baseline).

Safety bands (per architecture spec):
- 0-30:   SAFE
- 31-60:  WARNING
- 61-80:  HIGH_RISK
- 81-100: CRITICAL

Every score returns plain-language reasons so tourists and operators can
inspect exactly why a score was produced. Never used to reject or delay SOS.
"""

from typing import Any, Dict, List


def score_to_band(score: float) -> str:
    if score <= 30.0:
        return "SAFE"
    if score <= 60.0:
        return "WARNING"
    if score <= 80.0:
        return "HIGH_RISK"
    return "CRITICAL"


def compute_rule_safety_score(
    *,
    base_zone_risk: float,
    is_night: bool,
    inactivity_minutes: float,
    baseline_inactivity_minutes: float = 45.0,
    route_deviation_meters: float = 0.0,
) -> Dict[str, Any]:
    """Compute a deterministic 0-100 Safety Risk score with plain-language reasons."""
    zone = max(0.0, min(100.0, float(base_zone_risk)))
    inactivity = max(0.0, float(inactivity_minutes))
    baseline = max(1.0, float(baseline_inactivity_minutes))
    deviation = max(0.0, float(route_deviation_meters))

    reasons: List[Dict[str, Any]] = []

    # 1. Zone risk contribution (max 50 pts)
    zone_pts = round(zone * 0.50, 1)
    reasons.append(
        {
            "factor": "zone_risk",
            "points": zone_pts,
            "reason": f"Area base risk rating is {round(zone, 1)}/100.",
        }
    )

    # 2. Time-of-day contribution (max 15 pts)
    night_pts = 15.0 if is_night else 0.0
    reasons.append(
        {
            "factor": "time_of_day",
            "points": night_pts,
            "reason": (
                "Late-night hours increase vulnerability."
                if is_night
                else "Daytime hours have standard visibility."
            ),
        }
    )

    # 3. Inactivity vs personal baseline (max 20 pts)
    ratio = inactivity / baseline
    inactivity_pts = round(max(0.0, min(20.0, (ratio - 1.0) * 10.0)), 1)
    if inactivity_pts > 0:
        reasons.append(
            {
                "factor": "inactivity",
                "points": inactivity_pts,
                "reason": (
                    f"Stationary for {int(inactivity)} minutes "
                    f"({round(ratio, 1)}x your {int(baseline)}-minute baseline)."
                ),
            }
        )

    # 4. Route deviation (max 15 pts)
    deviation_pts = round(min(15.0, max(0.0, (deviation - 100.0) / 40.0)), 1)
    if deviation_pts > 0:
        reasons.append(
            {
                "factor": "route_deviation",
                "points": deviation_pts,
                "reason": f"Approximately {int(deviation)} meters away from expected route corridor.",
            }
        )

    # Sort reasons by point contribution descending
    reasons.sort(key=lambda r: r["points"], reverse=True)

    total = round(max(0.0, min(100.0, zone_pts + night_pts + inactivity_pts + deviation_pts)), 1)
    band = score_to_band(total)

    return {
        "rule_score": total,
        "band": band,
        "reasons": reasons,
        "scoring_mode": "rule_baseline",
    }
