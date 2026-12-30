"""M2 tests: SOS status state machine, post-SOS type picker, audit logs, is_demo, FCM resilience."""

from fastapi.testclient import TestClient

from app.core.security import create_access_token
from app.db.session import db
from app.main import app
from app.routers import emergency as emergency_router

client = TestClient(app)


def _headers(user_id: str, role: str = "TOURIST") -> dict[str, str]:
    token = create_access_token(
        {"sub": user_id, "email": f"{user_id}@example.com", "role": role}
    )
    return {"Authorization": f"Bearer {token}"}


def test_m2_sos_status_machine_and_audit_logs():
    tourist = _headers("m2-tourist-1", "TOURIST")
    other = _headers("m2-tourist-2", "TOURIST")
    operator = _headers("m2-operator-1", "OPERATOR")
    admin = _headers("m2-admin-1", "ADMIN")

    # 1. Trigger SOS without emergency_type (chosen afterwards) and mark as demo
    sos_res = client.post(
        "/emergency/sos",
        json={"latitude": 13.06, "longitude": 80.25, "is_demo": True},
        headers={**tourist, "Idempotency-Key": "m2-idem-state-001"},
    )
    assert sos_res.status_code == 201
    sos = sos_res.json()
    emg_id = sos["id"]
    assert sos["status"] == "NEW"
    assert sos["emergency_type"] == "unspecified"
    assert sos["is_demo"] is True

    # 2. Owner sets emergency_type afterwards; another tourist is forbidden
    assert (
        client.patch(f"/emergency/{emg_id}/type", json={"emergency_type": "medical"}, headers=other).status_code
        == 403
    )
    type_res = client.patch(
        f"/emergency/{emg_id}/type",
        json={"emergency_type": "medical"},
        headers=tourist,
    )
    assert type_res.status_code == 200
    assert type_res.json()["emergency_type"] == "medical"

    # Invalid emergency_type is rejected
    assert (
        client.patch(
            f"/emergency/{emg_id}/type",
            json={"emergency_type": "invalid_type"},
            headers=tourist,
        ).status_code
        == 422
    )

    # 3. Operator views queue and incident -> audit logs recorded
    assert client.get("/emergency/list", headers=operator).status_code == 200
    assert client.get(f"/emergency/{emg_id}", headers=operator).status_code == 200

    # 4. Operator transitions NEW -> ACKNOWLEDGED -> RESPONDING -> RESOLVED
    for next_status in ("ACKNOWLEDGED", "RESPONDING", "RESOLVED"):
        res = client.patch(
            f"/emergency/{emg_id}/status",
            json={"status": next_status, "operator_notes": f"Moved to {next_status}"},
            headers=operator,
        )
        assert res.status_code == 200
        assert res.json()["status"] == next_status

    # 5. Re-opening RESOLVED -> NEW must fail with 409 Conflict
    invalid = client.patch(
        f"/emergency/{emg_id}/status",
        json={"status": "NEW"},
        headers=operator,
    )
    assert invalid.status_code == 409

    # 6. Only ADMIN can view audit logs for an emergency
    assert client.get(f"/emergency/{emg_id}/audit", headers=tourist).status_code == 403
    assert client.get(f"/emergency/{emg_id}/audit", headers=operator).status_code == 403
    audit_res = client.get(f"/emergency/{emg_id}/audit", headers=admin)
    assert audit_res.status_code == 200
    actions = [entry["action"] for entry in audit_res.json()]
    assert "VIEW_EMERGENCY" in actions
    assert "UPDATE_STATUS_ACKNOWLEDGED" in actions
    assert "UPDATE_STATUS_RESPONDING" in actions
    assert "UPDATE_STATUS_RESOLVED" in actions


def test_m2_fcm_notification_failure_never_blocks_sos(monkeypatch):
    def _boom(_record):
        raise RuntimeError("FCM unreachable")

    monkeypatch.setattr(emergency_router.push_notifier, "notify_new_sos", _boom)

    res = client.post(
        "/emergency/sos",
        json={"latitude": 13.07, "longitude": 80.26, "is_demo": True},
        headers={**_headers("m2-tourist-fcm", "TOURIST"), "Idempotency-Key": "m2-idem-fcm-001"},
    )
    assert res.status_code == 201
    assert res.json()["status"] == "NEW"


def test_m2_outbox_records_demo_alert_without_coordinates():
    before = len(db.records("notification_outbox"))
    res = client.post(
        "/emergency/sos",
        json={"latitude": 13.081234, "longitude": 80.271234, "is_demo": True},
        headers={**_headers("m2-tourist-outbox", "TOURIST"), "Idempotency-Key": "m2-idem-outbox-001"},
    )
    assert res.status_code == 201
    outbox = db.records("notification_outbox")
    assert len(outbox) == before + 1
    latest = outbox[-1]
    assert latest["is_demo"] is True
    assert latest["delivery_state"] == "QUEUED_DRY_RUN"
    assert "latitude" not in latest
    assert "longitude" not in latest
