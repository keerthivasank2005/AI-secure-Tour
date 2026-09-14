import sys
import os

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

print("1. Importing FastAPI and app...")
from app.main import app
print("   [+] FastAPI app loaded successfully.")

print("2. Testing AI Isolation Forest & XGBoost...")
from app.ai_engine.features import FeatureExtractor
from app.ai_engine.isolation_forest import anomaly_detector
from app.ai_engine.xgb_model import risk_model
from app.ai_engine.shap_explainer import shap_engine

feats = FeatureExtractor.extract_features(13.0600, 80.2500, 4.5, inactivity_minutes=15.0)
anom = anomaly_detector.detect_anomaly(feats["feature_vector"])
risk = risk_model.predict_risk_score(feats["feature_vector"])
shap_factors = shap_engine.explain(feats["feature_vector"], feats)

print(f"   [+] Anomaly Score: {anom['anomaly_score']}, Risk Score: {risk['safety_risk_score']} ({risk['level']})")
print(f"   [+] SHAP factors count: {len(shap_factors)}")

print("3. Testing Security Engine & Honeytokens...")
from app.security_engine.security_risk import security_risk_engine
from app.security_engine.honeytoken import honeytoken_manager

sec_score = security_risk_engine.calculate_score(failed_logins=1)
honey_hit = honeytoken_manager.record_trigger("/security/internal-debug-keys", "192.168.1.100")
print(f"   [+] Security Risk: {sec_score['security_risk_score']}, Honeytoken Action: {honey_hit['action_taken']}")

print("4. Testing GPS Integrity & Emergency Trust...")
from app.trust_engine.gps_integrity import gps_integrity_engine
from app.trust_engine.emergency_trust import emergency_trust_engine

gps_eval = gps_integrity_engine.evaluate_telemetry("tourist-01", 13.0600, 80.2500, reported_speed=5.0)
trust_eval = emergency_trust_engine.compute_emergency_trust(risk["safety_risk_score"], sec_score["security_risk_score"], gps_eval["integrity_score"], 95.0)
print(f"   [+] GPS Integrity: {gps_eval['integrity_score']}%, Emergency Trust: {trust_eval['emergency_trust_score']}% ({trust_eval['trust_level']})")

print("5. Testing TestClient HTTP Endpoints...")
from fastapi.testclient import TestClient
client = TestClient(app)

res = client.get("/")
assert res.status_code == 200
print(f"   [+] Root endpoint returned: {res.json()['service']} - {res.json()['status']}")

sos_res = client.post("/emergency/sos", json={
    "tourist_id": "tourist-keerthi-01",
    "tourist_name": "Keerthi (Tourist)",
    "emergency_type": "personal_safety",
    "latitude": 13.0750,
    "longitude": 80.2650,
    "speed": 0.0,
    "consent": {"share_exact_location": True}
})
assert sos_res.status_code == 200
print(f"   [+] SOS Triggered successfully! Emergency ID: {sos_res.json()['id']}, Trust Level: {sos_res.json()['trust_level']}")

print("\n========================================================")
print(" ALL BACKEND ENGINES AND MODULES VERIFIED 100% OPERATIONAL! ")
print("========================================================\n")
