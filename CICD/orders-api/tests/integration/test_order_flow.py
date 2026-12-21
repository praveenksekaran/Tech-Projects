"""Integration test against a deployed environment (Test)."""

import os

import pytest
import requests

APP_URL = os.environ.get("APP_URL", "").rstrip("/")
pytestmark = pytest.mark.skipif(not APP_URL, reason="APP_URL not set")


def test_order_lifecycle():
    created = requests.post(
        f"{APP_URL}/orders",
        json={"item": "widget", "quantity": 100, "unit_price": 3.0},
        timeout=10,
    )
    assert created.status_code == 201
    assert created.json()["total"] == 255.0  # 100 * 3.0 * 0.85

    fetched = requests.get(f"{APP_URL}/orders/{created.json()['id']}", timeout=10)
    assert fetched.status_code == 200