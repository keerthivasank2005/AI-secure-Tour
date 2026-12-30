"""M4 tests: Transparent rule scorer, bands, reasons, route deviation, synthetic dataset labeling."""

from pathlib import Path

from app.ai_engine.rule_scorer import compute_rule_safety_score, score_to_band
from app.ai_engine.synthetic_data import (
    SYNTHETIC_DATASET_VERSION,
    generate_synthetic_safety_dataset,
)


def test_m4_rule_scorer_bands_and_reasons():
    # Low risk daytime walk
    safe = compute_rule_safety_score(
        base_zone_risk=15.0, is_night=False, inactivity_minutes=10.0, route_deviation_meters=20.0
    )
    assert safe["band"] == "SAFE"
    assert 0.0 <= safe["rule_score"] <= 30.0
    assert safe["scoring_mode"] == "rule_baseline"
    assert len(safe["reasons"]) >= 2

    # Elevated risk night walk with deviation
    warn = compute_rule_safety_score(
        base_zone_risk=45.0, is_night=True, inactivity_minutes=45.0, route_deviation_meters=260.0
    )
    assert warn["band"] == "WARNING"
    assert 31.0 <= warn["rule_score"] <= 60.0
    assert any(r["factor"] == "route_deviation" for r in warn["reasons"])

    # High risk: risky zone + night + inactivity
    high = compute_rule_safety_score(
        base_zone_risk=75.0, is_night=True, inactivity_minutes=90.0, route_deviation_meters=300.0
    )
    assert high["band"] == "HIGH_RISK"
    assert 61.0 <= high["rule_score"] <= 80.0
    assert any(r["factor"] == "inactivity" for r in high["reasons"])

    # Critical: extreme zone + night + long inactivity + large deviation
    crit = compute_rule_safety_score(
        base_zone_risk=95.0, is_night=True, inactivity_minutes=180.0, route_deviation_meters=800.0
    )
    assert crit["band"] == "CRITICAL"
    assert 81.0 <= crit["rule_score"] <= 100.0


def test_m4_band_boundaries():
    assert score_to_band(0.0) == "SAFE"
    assert score_to_band(30.0) == "SAFE"
    assert score_to_band(30.1) == "WARNING"
    assert score_to_band(60.0) == "WARNING"
    assert score_to_band(60.1) == "HIGH_RISK"
    assert score_to_band(80.0) == "HIGH_RISK"
    assert score_to_band(80.1) == "CRITICAL"
    assert score_to_band(100.0) == "CRITICAL"


def test_m4_synthetic_generator_is_reproducible_and_labeled():
    ds1 = generate_synthetic_safety_dataset(n_samples=25, seed=42)
    ds2 = generate_synthetic_safety_dataset(n_samples=25, seed=42)
    assert len(ds1) == 25
    assert ds1 == ds2
    assert all(row["is_synthetic"] is True for row in ds1)
    assert all(row["dataset_version"] == SYNTHETIC_DATASET_VERSION for row in ds1)
    assert all(0.0 <= row["rule_score"] <= 100.0 for row in ds1)
    assert all(0.0 <= row["synthetic_target_score"] <= 100.0 for row in ds1)


def test_m4_model_card_discloses_synthetic_limitations():
    card = Path(__file__).resolve().parents[2] / "docs" / "MODEL_CARD.md"
    assert card.exists()
    content = card.read_text(encoding="utf-8").lower()
    assert "synthetic" in content
    assert "never" in content
    assert "real-world accuracy" in content
