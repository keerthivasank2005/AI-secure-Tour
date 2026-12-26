import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest
from fastapi.testclient import TestClient
from app.core.security import create_access_token
from app.main import app


def _auth_headers(user_id: str, role: str = "TOURIST") -> dict[str, str]:
    token = create_access_token({"sub": user_id, "email": f"{user_id}@example.com", "role": role})
    return {"Authorization": f"Bearer {token}"}
from app.ai_engine.features import FeatureExtractor, haversine_distance_meters
from app.ai_engine.isolation_forest import anomaly_detector
from app.ai_engine.xgb_model import risk_model
from app.ai_engine.shap_explainer import shap_engine
from app.ai_engine.adaptive_checkin import adaptive_checkin_engine
from app.security_engine.security_risk import security_risk_engine
from app.trust_engine.gps_integrity import gps_integrity_engine
from app.trust_engine.emergency_trust import emergency_trust_engine

client = TestClient(app)


def test_root_and_health():
    res = client.get("/")
    assert res.status_code == 200
    assert res.json()["modules_active"] == 25

    health_res = client.get("/health")
    assert health_res.status_code == 200
    assert health_res.json()["status"] == "healthy"


def test_ai_feature_extraction():
    features = FeatureExtractor.extract_features(
        latitude=13.0600,
        longitude=80.2500,
        speed=4.0,
        inactivity_minutes=10.0
    )
    assert "feature_vector" in features
    assert len(features["feature_vector"]) == 6
    assert features["speed"] == 4.0


def test_ai_isolation_forest():
    res_normal = anomaly_detector.detect_anomaly([20.0, 0.0, 4.5, 10.0, 0.22, 14.0])
    assert "is_anomaly" in res_normal
    assert "anomaly_score" in res_normal

    res_anom = anomaly_detector.detect_anomaly([95.0, 1.0, 0.0, 240.0, 5.3, 3.0])
    assert res_anom["anomaly_score"] > res_normal["anomaly_score"]


def test_ai_xgb_model_and_shap():
    feat_vec = [75.0, 1.0, 2.0, 90.0, 2.0, 23.0]
    pred = risk_model.predict_risk_score(feat_vec)
    assert 0.0 <= pred["safety_risk_score"] <= 100.0
    assert pred["level"] in ["SAFE", "WARNING", "HIGH", "CRITICAL"]

    feat_dict = {"base_zone_risk": 75.0, "is_night": 1, "zone_name": "Harbor Strip"}
    shap_factors = shap_engine.explain(feat_vec, feat_dict)
    assert len(shap_factors) > 0
    assert "impact" in shap_factors[0]


def test_adaptive_checkin_engine():
    user = "tourist-test-101"
    eval1 = adaptive_checkin_engine.evaluate_checkin_need(user, current_inactivity_minutes=20.0)
    assert eval1["should_prompt_checkin"] is False

    eval2 = adaptive_checkin_engine.evaluate_checkin_need(user, current_inactivity_minutes=110.0)
    assert eval2["should_prompt_checkin"] is True


def test_security_risk_and_honeytoken():
    sec_score = security_risk_engine.calculate_score(failed_logins=3, honeytoken_hits=0)
    assert sec_score["security_risk_score"] > 30.0

    trap_res = client.get("/security/internal-debug-keys")
    assert trap_res.status_code == 200
    
    soc_res = client.get("/security/status", headers=_auth_headers("operator-1", "OPERATOR"))
    assert soc_res.status_code == 200
    assert soc_res.json()["honeytoken_hits_count"] >= 1


def test_gps_integrity_teleportation_detection():
    r1 = gps_integrity_engine.evaluate_telemetry("user-gps-test", 13.0600, 80.2500, reported_speed=5.0)
    assert r1["is_valid"] is True

    r2 = gps_integrity_engine.evaluate_telemetry("user-gps-test", 13.5000, 80.8000, reported_speed=0.0)
    assert r2["anomaly_detected"] in ["TELEPORTATION", "SPEED_VIOLATION"]
    assert r2["integrity_score"] < 50.0


def test_emergency_trust_composite_fusion():
    trust_res = emergency_trust_engine.compute_emergency_trust(
        safety_risk=95.0,
        security_risk=10.0,
        gps_integrity=98.0,
        device_trust=95.0
    )
    assert trust_res["emergency_trust_score"] > 80.0
    assert trust_res["trust_level"] == "HIGH_CONFIDENCE"


def test_sos_workflow_and_consent():
    sos_payload = {
        "tourist_id": "tourist-keerthi-01",
        "tourist_name": "Keerthi",
        "emergency_type": "personal_safety",
        "latitude": 13.0750,
        "longitude": 80.2650,
        "speed": 0.0,
        "consent": {
            "share_exact_location": True,
            "share_medical_info": True,
            "share_last_known_route": True
        }
    }
    tourist_headers = _auth_headers("tourist-keerthi-01", "TOURIST")
    operator_headers = _auth_headers("operator-01", "OPERATOR")
    sos_res = client.post("/emergency/sos", json=sos_payload, headers=tourist_headers)
    assert sos_res.status_code == 201
    data = sos_res.json()
    assert data["status"] == "NEW"
    assert data["emergency_trust_score"] > 0
    assert len(data["shap_factors"]) > 0

    emg_id = data["id"]
    patch_res = client.patch(f"/emergency/{emg_id}/status", json={
        "status": "RESPONDING",
        "operator_id": "Rajesh Kumar",
        "operator_notes": "Unit dispatched."
    }, headers=operator_headers)
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "RESPONDING"

    approximate_res = client.post("/emergency/sos", json={
        "tourist_id": "tourist-approximate-location",
        "emergency_type": "personal_safety",
        "latitude": 13.0754,
        "longitude": 80.2654,
        "consent": {
            "share_exact_location": False,
            "share_medical_info": False,
            "share_last_known_route": True,
            "share_device_telemetry": False
        }
    }, headers=_auth_headers("tourist-approximate-location", "TOURIST"))
    assert approximate_res.status_code == 201
    approximate = approximate_res.json()
    assert approximate["latitude"] == round(13.0754, 2)
    assert approximate["longitude"] == round(80.2654, 2)


def test_silent_companion_mode_privacy():
    comp_res = client.get(
        "/companion/status/tourist-keerthi-01",
        headers=_auth_headers("tourist-keerthi-01", "TOURIST"),
    )
    assert comp_res.status_code == 200
    comp_data = comp_res.json()
    assert comp_data["safety_level"] in ["SAFE", "WARNING", "CRITICAL"]
    assert "latitude" not in comp_data
    assert "longitude" not in comp_data


def test_group_travel_mesh_drift_detection():
    create_res = client.post("/group/create", json={
        "group_name": "Test Travellers",
        "leader_id": "leader-01",
        "leader_name": "Leader One",
        "max_radius_meters": 100.0,
        "latitude": 13.0600,
        "longitude": 80.2500
    }, headers=_auth_headers("leader-01", "TOURIST"))
    assert create_res.status_code == 200
    assert create_res.json()["members"][0]["latitude"] == 13.0600
    join_code = create_res.json()["join_code"]

    join_res = client.post("/group/join", json={
        "join_code": join_code,
        "user_id": "member-far",
        "user_name": "Far Member",
        "latitude": 13.0700,
        "longitude": 80.2500
    }, headers=_auth_headers("member-far", "TOURIST"))
    assert join_res.status_code == 200
    assert join_res.json()["drift_alert_count"] >= 1
    assert join_res.json()["members"][1]["is_drifted"] is True


def test_multilingual_assistant_all_languages():
    languages = ["en", "ta", "hi", "te", "ml", "kn"]
    headers = _auth_headers("tourist-01", "TOURIST")
    for lang in languages:
        chat_res = client.post("/assistant/chat", json={
            "user_id": "tourist-01",
            "message": "I am in danger, help me!",
            "language": lang
        }, headers=headers)
        assert chat_res.status_code == 200
        assert chat_res.json()["escalate_to_sos"] is True
        assert len(chat_res.json()["reply"]) > 0


def test_post_incident_debrief():
    debrief_payload = {
        "emergency_id": 101,
        "user_id": "tourist-keerthi-01",
        "rating": 5,
        "feedback_text": "Response was exceptionally fast.",
        "ai_risk_accuracy_rating": "ACCURATE",
        "safety_recommendations_helpful": True
    }
    d_res = client.post(
        "/debrief/submit",
        json=debrief_payload,
        headers=_auth_headers("tourist-keerthi-01", "TOURIST"),
    )
    assert d_res.status_code == 200
    d_id = d_res.json()["id"]

    appr_res = client.patch(
        f"/debrief/{d_id}/approve-training",
        headers=_auth_headers("admin-01", "ADMIN"),
    )
    assert appr_res.status_code == 200
    assert appr_res.json()["approved_for_training"] is True
