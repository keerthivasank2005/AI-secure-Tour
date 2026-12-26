"""Regression tests for S0 (Stabilise) fixes."""

import subprocess
import sys

from fastapi.testclient import TestClient

from app.ai_engine.isolation_forest import TrajectoryAnomalyDetector
from app.ai_engine.shap_explainer import ExplainabilityEngine
from app.ai_engine.xgb_model import SafetyRiskModel
from app.core.config import Settings
from app.core.security import create_access_token, normalize_role, verify_password
from app.db.session import DataStore
from app.main import app
from app.routers import emergency as emergency_router

client = TestClient(app)


def _headers(user_id: str, role: str = "TOURIST") -> dict[str, str]:
    token = create_access_token(
        {"sub": user_id, "email": f"{user_id}@example.com", "role": role}
    )
    return {"Authorization": f"Bearer {token}"}


def test_s0_1_ml_modules_work_with_blocked_imports(monkeypatch):
    """App and fallback scorers must work even when shap/xgboost/sklearn are unavailable."""
    monkeypatch.setitem(sys.modules, "shap", None)
    monkeypatch.setitem(sys.modules, "xgboost", None)
    monkeypatch.setitem(sys.modules, "sklearn", None)
    monkeypatch.setitem(sys.modules, "sklearn.ensemble", None)

    assert client.get("/health").status_code == 200

    detector = TrajectoryAnomalyDetector()
    iso_res = detector.detect_anomaly([80.0, 1.0, 0.0, 180.0, 4.0, 23.0])
    assert iso_res["mode"] == "rule_fallback"
    assert 0.0 <= iso_res["anomaly_score"] <= 1.0

    risk = SafetyRiskModel()
    pred = risk.predict_risk_score([80.0, 1.0, 0.0, 180.0, 4.0, 23.0])
    assert pred["mode"] == "rule_baseline"
    assert 0.0 <= pred["safety_risk_score"] <= 100.0

    explainer = ExplainabilityEngine()
    factors = explainer.explain([80.0, 1.0, 0.0, 180.0, 4.0, 23.0], {"zone_name": "Test Zone"})
    assert len(factors) > 0
    assert "impact" in factors[0]


def test_s0_2_sensitive_routes_require_auth_and_enforce_ownership():
    # Unauthenticated calls must be rejected with 401
    for method, path in [
        ("GET", "/emergency/list"),
        ("GET", "/emergency/mine"),
        ("POST", "/emergency/sos"),
        ("POST", "/safety/telemetry"),
        ("GET", "/safety/risk-score/someone"),
        ("GET", "/security/status"),
        ("GET", "/security/events"),
        ("GET", "/security/honeytoken-hits"),
        ("GET", "/security/gps-anomalies"),
        ("GET", "/companion/status/someone"),
        ("POST", "/assistant/chat"),
        ("GET", "/debrief/list"),
        ("GET", "/simulation/steps"),
    ]:
        res = client.request(method, path)
        assert res.status_code == 401, f"Expected 401 for {method} {path}, got {res.status_code}"

    # Tourist A creates an SOS claiming to be Tourist B -> identity MUST come from token
    res_a = client.post(
        "/emergency/sos",
        json={"tourist_id": "tourist-b", "latitude": 13.06, "longitude": 80.25},
        headers=_headers("tourist-a", "TOURIST"),
    )
    assert res_a.status_code == 201
    assert res_a.json()["user_id"] == "tourist-a"
    sos_id = res_a.json()["id"]

    # Tourist B cannot read Tourist A's SOS
    res_b = client.get(f"/emergency/{sos_id}", headers=_headers("tourist-b", "TOURIST"))
    assert res_b.status_code == 403

    # Tourist cannot call operator/admin endpoints
    assert client.get("/emergency/list", headers=_headers("tourist-a", "TOURIST")).status_code == 403
    assert client.get("/security/status", headers=_headers("tourist-a", "TOURIST")).status_code == 403
    assert client.get("/debrief/list", headers=_headers("tourist-a", "TOURIST")).status_code == 403
    assert client.get("/simulation/steps", headers=_headers("tourist-a", "TOURIST")).status_code == 403


def test_s0_2_client_cannot_submit_checkin_timeout():
    res = client.post(
        "/safety/checkin/respond",
        json={"user_id": "tourist-a", "response": "TIMEOUT"},
        headers=_headers("tourist-a", "TOURIST"),
    )
    assert res.status_code == 422


def test_s0_3_no_hardcoded_secrets_no_plain_fallback_no_wildcard_cors(monkeypatch):
    monkeypatch.delenv("JWT_SECRET", raising=False)
    monkeypatch.delenv("HONEYTOKEN_SECRET_VALUE", raising=False)
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    defaults = Settings(_env_file=None)
    assert defaults.JWT_SECRET == ""
    assert defaults.HONEYTOKEN_SECRET_VALUE == ""
    assert "*" not in defaults.CORS_ORIGINS

    # Plaintext password fallback must ALWAYS be rejected
    assert verify_password("secret123", "$plain$secret123") is False
    assert verify_password("", "") is False


def test_s0_4_sos_idempotency_and_scoring_failure_resilience(monkeypatch):
    headers = {**_headers("tourist-idem", "TOURIST"), "Idempotency-Key": "idem-key-001"}
    payload = {"latitude": 13.07, "longitude": 80.26}

    first = client.post("/emergency/sos", json=payload, headers=headers)
    second = client.post("/emergency/sos", json=payload, headers=headers)
    assert first.status_code == 201
    assert second.status_code == 200
    assert first.json()["id"] == second.json()["id"]

    # Simulate scoring engine crashing: SOS must still commit & confirm 201
    def _boom(*args, **kwargs):
        raise RuntimeError("scoring engine down")

    monkeypatch.setattr(emergency_router.gps_integrity_engine, "evaluate_telemetry", _boom)
    res_fail = client.post(
        "/emergency/sos",
        json=payload,
        headers={**_headers("tourist-idem", "TOURIST"), "Idempotency-Key": "idem-key-002"},
    )
    assert res_fail.status_code == 201
    assert res_fail.json()["status"] == "NEW"
    assert res_fail.json()["trust_level"] == "PENDING"


def test_s0_5_sequence_rpc_param_and_uppercase_roles():
    captured = {}

    class _FakeExec:
        def execute(self):
            return type("Resp", (), {"data": 42})()

    class _FakeClient:
        def rpc(self, name, params):
            captured["name"] = name
            captured["params"] = params
            return _FakeExec()

    store = DataStore(_FakeClient())
    assert store.next_id("emergency") == 42
    assert captured == {"name": "next_backend_sequence", "params": {"p_sequence_name": "emergency"}}

    assert normalize_role("tourist") == "TOURIST"
    assert normalize_role("operator") == "OPERATOR"
    assert normalize_role("ADMIN") == "ADMIN"
    assert normalize_role("super_hacker") == "TOURIST"


def test_s0_6_no_tracked_pyc_files():
    result = subprocess.run(
        ["git", "ls-files", "*.pyc"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.strip() == ""


def test_s0_7_new_supabase_env_var_names():
    s = Settings(
        _env_file=None,
        SUPABASE_PUBLISHABLE_KEY="pk-test",
        SUPABASE_SECRET_KEY="sk-test",
    )
    assert s.SUPABASE_PUBLISHABLE_KEY == "pk-test"
    assert s.SUPABASE_SECRET_KEY == "sk-test"
