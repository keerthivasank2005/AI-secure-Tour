"""M5 GPS Verification Helper — labels anomalies as UNVERIFIED, never 'spoofing'.

Safety rule: Verification results are for operator context ONLY and must NEVER
reject, delay, downgrade out of sight, or hide an SOS.
"""

from typing import Any, Dict, List


def assess_gps_verification(
    *,
    accuracy_meters: float = 10.0,
    calculated_speed_kmh: float = 0.0,
    distance_jump_meters: float = 0.0,
    is_mock_reported: bool = False,
    max_plausible_speed_kmh: float = 300.0,
    max_acceptable_accuracy_m: float = 150.0,
) -> Dict[str, Any]:
    """Return a transparent GPS integrity assessment (0-100) with UNVERIFIED labeling."""
    score = 100.0
    reasons: List[str] = []

    if is_mock_reported:
        score -= 45.0
        reasons.append("Device reported a mock location flag (unverified signal).")

    if accuracy_meters > max_acceptable_accuracy_m:
        score -= 25.0
        reasons.append(
            f"Low GPS accuracy ({round(accuracy_meters, 1)}m exceeds {int(max_acceptable_accuracy_m)}m threshold)."
        )

    if calculated_speed_kmh > max_plausible_speed_kmh and distance_jump_meters > 1000.0:
        score -= 55.0
        reasons.append(
            f"Sudden position jump ({round(distance_jump_meters, 0)}m at "
            f"{round(calculated_speed_kmh, 1)} km/h implied speed) — marked unverified."
        )

    final_score = round(max(0.0, min(100.0, score)), 1)
    is_verified = final_score >= 60.0 and not reasons

    return {
        "gps_integrity_score": final_score,
        "verification_state": "VERIFIED" if is_verified else "UNVERIFIED",
        "reasons": reasons or ["Location signal consistent with expected accuracy and travel speed."],
        "advisory_only": True,
    }
