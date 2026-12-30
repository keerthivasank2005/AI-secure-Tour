"""Safe LOCAL-ONLY security simulation script for AI-SecureTour (M5).

Refuses to target any non-localhost host. Never attacks external systems or
contacts real emergency services.
"""

import sys
from urllib.parse import urlparse

import httpx

ALLOWED_HOSTS = {"127.0.0.1", "localhost", "::1"}


def validate_local_target(base_url: str) -> str:
    parsed = urlparse(base_url)
    if parsed.scheme not in {"http", "https"} or (parsed.hostname or "").lower() not in ALLOWED_HOSTS:
        raise ValueError(
            f"Refusing to run attack simulation against non-local host: {base_url!r}. "
            "Only localhost/127.0.0.1 is permitted."
        )
    return base_url.rstrip("/")


def run_local_simulation(base_url: str = "http://127.0.0.1:8000") -> dict:
    target = validate_local_target(base_url)
    results = {}
    with httpx.Client(timeout=5.0) as client:
        # 1. Trigger decoy honeytoken endpoint
        honey = client.get(f"{target}/security/internal-debug-keys")
        results["honeytoken_status"] = honey.status_code

        # 2. Confirm unauthenticated request to sensitive route is blocked (401)
        unauth = client.get(f"{target}/emergency/list")
        results["unauth_emergency_list_status"] = unauth.status_code

        # 3. Confirm unauthenticated request to SOC events is blocked (401)
        soc = client.get(f"{target}/security/events")
        results["unauth_security_events_status"] = soc.status_code

    return results


if __name__ == "__main__":
    url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
    print(run_local_simulation(url))
