"""M3 tests: Consent-gated location, geofence entry/exit, server-side check-in escalation, retention."""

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


def test_m3_geofence_entry_and_exit_on_recorded_route():
    db.append(
        "risk_zones",
        {
            "id": "zone-m3-test",
            "name": "M3 Test Warning Zone",
            "zone_type": "WARNING",
            "coordinates": [
                [13.0700, 80.2600],
                [13.0700, 80.2800],
                [13.0900, 80.2800],
                [13.0900, 80.2600],
            ],
            "base_risk": 55,
            "is_active": True,
        },
    )

    tourist = _headers("m3-route-user", "TOURIST")

    # Point 1: outside zone -> no events
    r1 = client.post(
        "/location/ingest",
        json={"latitude": 13.0500, "longitude": 80.2500},
        headers=tourist,
    )
    assert r1.status_code == 200
    assert r1.json()["zone_events"] == []

    # Point 2: inside zone -> ENTER
    r2 = client.post(
        "/location/ingest",
        json={"latitude": 13.0800, "longitude": 80.2700},
        headers=tourist,
    )
    assert r2.status_code == 200
    assert [e["event_type"] for e in r2.json()["zone_events"]] == ["ENTER"]

    # Point 3: still inside -> no duplicate ENTER
    r3 = client.post(
        "/location/ingest",
        json={"latitude": 13.0810, "longitude": 80.2710},
        headers=tourist,
    )
    assert r3.status_code == 200
    assert r3.json()["zone_events"] == []

    # Point 4: leave zone -> EXIT
    r4 = client.post(
        "/location/ingest",
        json={"latitude": 13.0500, "longitude": 80.2500},
        headers=tourist,
    )
    assert r4.status_code == 200
    assert [e["event_type"] for e in r4.json()["zone_events"]] == ["EXIT"]

    # Verify history recorded on mine endpoint
    mine = client.get("/location/zone-events/mine", headers=tourist)
    assert mine.status_code == 200
    types = [e["event_type"] for e in mine.json()["events"]]
    assert "ENTER" in types and "EXIT" in types


def test_m3_consent_revocation_blocks_location_ingest():
    tourist = _headers("m3-consent-user", "TOURIST")
    revoke = client.post(
        "/location/consent",
        json={"exact_location_granted": False},
        headers=tourist,
    )
    assert revoke.status_code == 200

    res = client.post(
        "/location/ingest",
        json={"latitude": 13.06, "longitude": 80.25},
        headers=tourist,
    )
    assert res.status_code == 403


def test_m3_server_side_checkin_escalation_and_isolation():
    tourist_a = _headers("m3-chk-a", "TOURIST")
    tourist_b = _headers("m3-chk-b", "TOURIST")
    operator = _headers("m3-op", "OPERATOR")

    # 1. Create check-in for Tourist A
    created = client.post(
        "/location/checkins",
        json={"due_in_seconds": 60, "trigger_reason": "NIGHT_WALK"},
        headers=tourist_a,
    )
    assert created.status_code == 201
    chk_id = created.json()["id"]
    assert created.json()["status"] == "PENDING"

    # 2. Tourist B cannot respond to Tourist A's check-in
    assert (
        client.post(
            f"/location/checkins/{chk_id}/respond",
            json={"response": "CONFIRMED_SAFE"},
            headers=tourist_b,
        ).status_code
        == 403
    )

    # 3. Client cannot submit TIMEOUT / ESCALATED
    assert (
        client.post(
            f"/location/checkins/{chk_id}/respond",
            json={"response": "TIMEOUT"},
            headers=tourist_a,
        ).status_code
        == 422
    )

    # 4. Backdate due_at to simulate phone dying / losing signal
    for key, rec in db.records_with_keys("checkins"):
        if rec.get("id") == chk_id:
            rec["due_at"] = datetime.now(timezone.utc) - timedelta(seconds=5)
            db.update_record("checkins", key, rec)

    # Tourist cannot run server escalation job
    assert client.post("/location/checkins/process-due", headers=tourist_a).status_code == 403

    # Operator/worker runs escalation job
    proc = client.post("/location/checkins/process-due", headers=operator)
    assert proc.status_code == 200
    assert chk_id in proc.json()["escalated_ids"]

    # Check-in is now ESCALATED; late SAFE response returns 409
    mine = client.get("/location/checkins/mine", headers=tourist_a)
    assert mine.status_code == 200
    target = next(c for c in mine.json()["checkins"] if c["id"] == chk_id)
    assert target["status"] == "ESCALATED"
    assert (
        client.post(
            f"/location/checkins/{chk_id}/respond",
            json={"response": "CONFIRMED_SAFE"},
            headers=tourist_a,
        ).status_code
        == 409
    )


def test_m3_location_retention_prunes_expired_points():
    tourist = _headers("m3-retention-user", "TOURIST")
    admin = _headers("m3-retention-admin", "ADMIN")

    old_time = datetime.now(timezone.utc) - timedelta(days=45)
    assert (
        client.post(
            "/location/ingest",
            json={"latitude": 13.06, "longitude": 80.25, "recorded_at": old_time.isoformat()},
            headers=tourist,
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/location/ingest",
            json={"latitude": 13.07, "longitude": 80.26},
            headers=tourist,
        ).status_code
        == 200
    )

    assert client.post("/location/retention/prune", headers=tourist).status_code == 403
    pruned = client.post("/location/retention/prune", headers=admin)
    assert pruned.status_code == 200
    assert pruned.json()["removed_count"] >= 1

    remaining = db.map_get("location_history", "m3-retention-user", [])
    assert len(remaining) == 1
