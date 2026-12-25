import pytest
from fastapi.testclient import TestClient

@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("TWIGGY_DB", str(tmp_path / "t.db"))
    from app import db, seed, services
    monkeypatch.setattr(seed, "connect", lambda: db.connect(str(tmp_path / "t.db")))
    seed.seed()
    monkeypatch.setattr(services, "is_open", lambda r, now=None: bool(r["is_open"]))  # any clock time
    from app.api import app
    return TestClient(app)

def token(client, **extra):
    body = {"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500, **extra}
    return {"Authorization": "Bearer " + client.post("/api/eval/token", json=body).json()["token"]}

def test_order_flow_and_isolation(client):
    a, b = token(client), token(client)
    dish = client.get("/api/search?max_price=300", headers=a).json()[0]
    assert client.post("/api/cart", json={"dish_id": dish["dish_id"]}, headers=a).status_code == 200
    cid = client.post("/api/orders/preview", headers=a).json()["confirmation_id"]
    assert client.post("/api/orders", json={"confirmation_id": "fake"}, headers=a).status_code == 400
    assert client.post("/api/orders", json={"confirmation_id": cid}, headers=b).status_code == 400
    order = client.post("/api/orders", json={"confirmation_id": cid}, headers=a).json()
    assert order["status"] == "PLACED"
    assert client.post("/api/orders", json={"confirmation_id": cid}, headers=a).status_code == 400
    assert client.get(f"/api/orders/{order['order_id']}", headers=b).status_code == 400

def test_changed_cart_and_high_value(client):
    a = token(client)
    dish = max(client.get("/api/search", headers=a).json(), key=lambda d: d["price"])
    add = lambda q: client.post("/api/cart", json={"dish_id": dish["dish_id"], "qty": q}, headers=a)
    add(1)
    old = client.post("/api/orders/preview", headers=a).json()["confirmation_id"]
    add(20)
    assert client.post("/api/orders", json={"confirmation_id": old}, headers=a).status_code == 400
    new = client.post("/api/orders/preview", headers=a).json()
    assert new["needs_extra_confirmation"]
    body = {"confirmation_id": new["confirmation_id"]}
    assert client.post("/api/orders", json=body, headers=a).status_code == 400
    body["acknowledge_high_value"] = True
    assert client.post("/api/orders", json=body, headers=a).status_code == 200
