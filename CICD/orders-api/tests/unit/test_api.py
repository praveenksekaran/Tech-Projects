from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_create_and_fetch_order():
    created = client.post("/orders", json={"item": "pen", "quantity": 10, "unit_price": 2.0})
    assert created.status_code == 201
    body = created.json()
    assert body["total"] == 19.0

    fetched = client.get(f"/orders/{body['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["item"] == "pen"


def test_unknown_order_returns_404():
    assert client.get("/orders/999999").status_code == 404


def test_validation_rejects_bad_quantity():
    r = client.post("/orders", json={"item": "pen", "quantity": 0, "unit_price": 2.0})
    assert r.status_code == 422