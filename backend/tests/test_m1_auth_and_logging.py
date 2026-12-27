"""M1 tests: Supabase Auth verification mode and PII-scrubbing log filter."""

import asyncio
from pathlib import Path

from app.core.config import settings
from app.core.logging_utils import scrub_pii
from app.core.security import verify_supabase_access_token
from app.db.session import db


def test_m1_pii_scrubber_redacts_tokens_coords_emails_and_phones():
    sample = (
        "Authorization: Bearer aaa.bbb.ccc "
        "email=tourist@example.com phone=+91 9876543210 "
        'latitude: 13.061234 "longitude": 80.251234'
    )
    scrubbed = scrub_pii(sample)
    assert "aaa.bbb.ccc" not in scrubbed
    assert "tourist@example.com" not in scrubbed
    assert "9876543210" not in scrubbed
    assert "13.061234" not in scrubbed
    assert "80.251234" not in scrubbed
    assert "[REDACTED]" in scrubbed
    assert "[EMAIL_REDACTED]" in scrubbed
    assert "[PHONE_REDACTED]" in scrubbed
    assert "[COORD_REDACTED]" in scrubbed


def test_m1_supabase_token_verification_fails_closed_without_config(monkeypatch):
    monkeypatch.setattr(settings, "SUPABASE_URL", "")
    monkeypatch.setattr(settings, "SUPABASE_PUBLISHABLE_KEY", "")
    result = asyncio.run(verify_supabase_access_token("fake.jwt.token"))
    assert result is None


def test_m1_supabase_token_verification_resolves_profile_role(monkeypatch):
    monkeypatch.setattr(settings, "SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setattr(settings, "SUPABASE_PUBLISHABLE_KEY", "pk-test")
    db.map_set("profiles", "user-supa-1", {"id": "user-supa-1", "role": "operator"})

    class _FakeResp:
        status_code = 200

        def json(self):
            return {"id": "user-supa-1", "email": "op@example.com"}

    class _FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def get(self, url, headers=None):
            assert url == "https://example.supabase.co/auth/v1/user"
            assert headers["apikey"] == "pk-test"
            assert headers["Authorization"] == "Bearer valid-token"
            return _FakeResp()

    import app.core.security as sec_mod

    monkeypatch.setattr(sec_mod.httpx, "AsyncClient", _FakeAsyncClient)
    result = asyncio.run(verify_supabase_access_token("valid-token"))
    assert result == {
        "sub": "user-supa-1",
        "email": "op@example.com",
        "role": "OPERATOR",
        "auth_provider": "supabase",
    }


def test_m1_migration_and_pgtap_files_exist_and_keep_backend_records():
    root = Path(__file__).resolve().parents[2]
    migration = root / "database" / "migrations" / "20261227000100_m1_typed_schema_and_rls.sql"
    pgtap = root / "database" / "tests" / "rls_isolation_test.sql"

    assert migration.exists()
    assert pgtap.exists()
    sql = migration.read_text(encoding="utf-8")
    assert "ENABLE ROW LEVEL SECURITY" in sql
    assert "DROP TABLE" not in sql.upper()
    assert "TRUNCATE" not in sql.upper()
