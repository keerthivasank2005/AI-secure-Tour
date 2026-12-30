"""M5 tests: UNVERIFIED GPS labeling, separate scores, low-trust SOS resilience, local attack-sim guard."""

import pytest
from fastapi.testclient import TestClient

from app.core.security import create_access_token
from app.main import app
from app.routers import emergency as emergency_router
from app.trust_engine.gps_verification import assess_gps_verification
from scripts.simulate_local_security import validate_local_target

client = TestClient(app)


def _headers(user_id: str, role: str = "TOURIST") -> dict[str, str]:
    token = create_access_token(
        {"sub": user_id, "email": f"{user_id}@example.com", "role": role}
    )
    return {"Authorization": f"Bearer {token}"}


def test_m5_gps_anomalies_are_labeled_unverified_never_spoofing():
    clean = assess_gps_verification(accuracy_meters=8.0, calculated_speed_kmh=4.0)
    assert clean["verification_state"] == "VERIFIED"
    assert clean["advisory_only"] is True

    mock_flag = assess_gps_verification(is_mock_reported=True)
    assert mock_flag["verification_state"] == "UNVERIFIED"
    assert "spoof" not in str(mock_flag).lower()

    jump = assess_gps_verification(calculated_speed_kmh=900.0, distance_jump_meters=15000.0)
    assert jump["verification_state"] == "UNVERIFIED"
    assert jump["gps_integrity_score"] < 50.0
    assert "spoof" not in str(jump).lower()

    poor_acc = assess_gps_verification(accuracy_meters=500.0)
    assert poor_acc["verification_state"] == "UNVERIFIED"


def test_m5_low_trust_score_never_blocks_or_hides_sos(monkeypatch):
    def _low_integrity(*args, **kwargs):
        return {
            "is_valid": False,
            "integrity_score": 5.0,
            "anomaly_detected": "UNVERIFIED_JUMP",
            "calculated_speed_kmh": 1200.0,
            "distance_jump_meters": 50000.0,
            "time_delta_seconds": 10.0,
            "recommendation": "UNVERIFIED location signal — verify with tourist.",
        }

    monkeypatch.setattr(emergency_router.gps_integrity_engine, "evaluate_telemetry", _low_integrity)

    tourist = _headers("m5-low-trust-user", "TOURIST")
    operator = _headers("m5-operator", "OPERATOR")

    res = client.post(
        "/emergency/sos",
        json={"latitude": 13.06, "longitude": 80.25, "is_demo": True},
        headers={**tourist, "Idempotency-Key": "m5-low-trust-idem-001"},
    )
    assert res.status_code == 201
    sos = res.json()
    assert sos["status"] == "NEW"
    assert sos["trust_level"] == "VERIFICATION_REQUIRED"

    # Must STILL appear in operator triage queue
    queue = client.get("/emergency/list", headers=operator)
    assert queue.status_code == 200
    assert any(item["id"] == sos["id"] for item in queue.json())


def test_m5_honeytoken_raises_security_events_and_keeps_scores_separate():
    assert client.get("/security/internal-debug-keys").status_code == 200
    operator = _headers("m5-soc-op", "OPERATOR")
    soc = client.get("/security/status", headers=operator)
    assert soc.status_code == 200
    data = soc.json()
    assert data["honeytoken_hits_count"] >= 1
    assert data["security_risk_score"] > 0
    assert "safety_risk" not in data


def test_m5_attack_sim_refuses_non_local_targets():
    assert validate_local_target("http://127.0.0.1:8000") == "http://127.0.0.1:8000"
    assert validate_local_target("http://localhost:8000/") == "http://localhost:8000"
    with pytest.raises(ValueError):
        validate_local_target("https://example.com")
    with pytest.raises(ValueError):
        validate_local_target("http://8.8.8.8:8000")
