"""Reproducible SYNTHETIC data generator for Safety Engine evaluation (M4).

IMPORTANT: This generator produces **SYNTHETIC** data only.
Metrics computed on this data must NEVER be presented as real-world accuracy.
"""

import random
from typing import Any, Dict, List

from app.ai_engine.rule_scorer import compute_rule_safety_score

SYNTHETIC_DATASET_VERSION = "synthetic-v1"


def generate_synthetic_safety_dataset(
    n_samples: int = 500, seed: int = 42
) -> List[Dict[str, Any]]:
    """Generate deterministic synthetic tourist safety scenarios."""
    rng = random.Random(seed)
    rows: List[Dict[str, Any]] = []

    for idx in range(n_samples):
        base_zone_risk = round(rng.uniform(5.0, 95.0), 1)
        hour = rng.randint(0, 23)
        is_night = hour >= 21 or hour <= 5
        inactivity_minutes = round(rng.uniform(0.0, 180.0), 1)
        route_deviation_meters = round(rng.uniform(0.0, 900.0), 1)
        speed_kmh = round(rng.uniform(0.0, 12.0), 2)

        rule_result = compute_rule_safety_score(
            base_zone_risk=base_zone_risk,
            is_night=is_night,
            inactivity_minutes=inactivity_minutes,
            route_deviation_meters=route_deviation_meters,
        )

        # Noisy synthetic target (purely for shadow-model pipeline testing)
        noise = rng.gauss(0.0, 4.0)
        synthetic_label_score = round(
            max(0.0, min(100.0, rule_result["rule_score"] + noise)), 1
        )

        rows.append(
            {
                "sample_id": idx,
                "is_synthetic": True,
                "dataset_version": SYNTHETIC_DATASET_VERSION,
                "features": {
                    "base_zone_risk": base_zone_risk,
                    "is_night": 1 if is_night else 0,
                    "speed_kmh": speed_kmh,
                    "inactivity_minutes": inactivity_minutes,
                    "inactivity_ratio": round(inactivity_minutes / 45.0, 3),
                    "route_deviation_meters": route_deviation_meters,
                    "hour": hour,
                },
                "rule_score": rule_result["rule_score"],
                "rule_band": rule_result["band"],
                "synthetic_target_score": synthetic_label_score,
            }
        )

    return rows
