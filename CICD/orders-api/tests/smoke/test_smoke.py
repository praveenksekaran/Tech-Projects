"""Post-deploy smoke test: is the right build up and healthy?"""

import os
import time

import pytest
import requests

APP_URL = os.environ.get("APP_URL", "").rstrip("/")
EXPECTED_SHA = os.environ.get("EXPECTED_SHA")

pytestmark = pytest.mark.skipif(not APP_URL, reason="APP_URL not set")


def _get_health(retries: int = 10, delay: float = 6.0) -> requests.Response:
    """The load balancer can lag behind ECS; retry before failing."""
    last: Exception | None = None
    for _ in range(retries):
        try:
            r = requests.get(f"{APP_URL}/health", timeout=10)
            if r.status_code == 200:
                return r
        except requests.RequestException as exc:
            last = exc
        time.sleep(delay)
    raise AssertionError(f"service not healthy at {APP_URL}: {last}")


def test_service_is_healthy():
    assert _get_health().json()["status"] == "ok"


def test_expected_build_is_running():
    if not EXPECTED_SHA:
        pytest.skip("EXPECTED_SHA not set")
    assert _get_health().json()["version"] == EXPECTED_SHA