"""M7 tests: Silent Companion expiring/revocable links, offline safety info, aggregated heatmap."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.core.security import create_access_token
from app.db.session import db
from app.main import app

client = TestClient(app)


def _headers(user_id: str, role: str = "TOURIST") -> dict[str, str]:
    token = create_access_token(
        {"sub": user_id, "email": f"{user_id}@example.com", "role": role}
    )
    return {"Authorization": f"Bearer {token}"}


def test_m7_companion_link_hash_privacy_revoke_and_expiry():
    owner = _headers("m7-owner", "TOURIST")
    other = _headers("m7-other", "TOURIST")

    created = client.post("/companion-links", json={"ttl_minutes": 30}, headers=owner)
    assert created.status_code == 201
    link_id = created.json()["id"]
    raw_token = created.json()["share_token"]

    # Raw token must NOT be stored in DB (only SHA-256 hash)
    stored = next(r for r in db.records("companion_links") if r.get("id") == link_id)
    assert stored["token_hash"] != raw_token
    assert raw_token not in str(stored)

    # Public viewer sees status only — no precise coords, email, or phone
    view = client.get(f"/companion-links/view/{raw_token}")
    assert view.status_code == 200
    body = view.json()
    assert body["safety_level"] in {"SAFE", "WARNING", "HIGH", "CRITICAL"}
    assert "latitude" not in body
    assert "longitude" not in body
    assert "user_id" not in body

    # Other user cannot revoke
    assert client.delete(f"/companion-links/{link_id}", headers=other).status_code == 403

    # Owner revokes -> subsequent view returns 410 Gone
    assert client.delete(f"/companion-links/{link_id}", headers=owner).status_code == 200
    assert client.get(f"/companion-links/view/{raw_token}").status_code == 410

    # Expired link also returns 410 Gone
    exp_created = client.post("/companion-links", json={"ttl_minutes": 10}, headers=owner)
    exp_id = exp_created.json()["id"]
    exp_token = exp_created.json()["share_token"]
    for key, rec in db.records_with_keys("companion_links"):
        if rec.get("id") == exp_id:
            rec["expires_at"] = datetime.now(timezone.utc) - timedelta(minutes=1)
            db.update_record("companion_links", key, rec)
    assert client.get(f"/companion-links/view/{exp_token}").status_code == 410


def test_m7_offline_info_all_languages_and_aggregated_heatmap():
    for lang in ("en", "ta", "hi", "te", "ml", "kn"):
        res = client.get(f"/features/offline-info?language={lang}")
        assert res.status_code == 200
        numbers = {item["number"] for item in res.json()["emergency_numbers"]}
        assert "112" in numbers
        assert "academic prototype" in res.json()["disclaimer"].lower()

    db.append(
        "risk_zones",
        {
            "id": "m7-zone-1",
            "name": "M7 Harbor Zone",
            "zone_type": "WARNING",
            "coordinates": [[13.0612, 80.2512], [13.0712, 80.2512], [13.0712, 80.2612]],
            "base_risk": 50,
            "is_active": True,
        },
    )
    hm = client.get("/features/heatmap", headers=_headers("m7-hm-user", "TOURIST"))
    assert hm.status_code == 200
    data = hm.json()
    assert data["aggregated"] is True
    assert "user_id" not in str(data)
    assert len(data["buckets"]) >= 1

    svc = client.get("/features/services/cached")
    assert svc.status_code == 200
    assert len(svc.json()["services"]) >= 1
