"""Integration tests: bid boundary, settlement time and sale creation."""

from src.models import Lot
from src.time_utils import utc_now_naive


def register_and_login(client, email, role):
    response = client.post(
        "/api/auth/register",
        json={"email": email, "password": "password123", "full_name": email, "role": role},
    )
    assert response.status_code == 201
    response = client.post("/api/auth/login", json={"email": email, "password": "password123"})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def create_lot(client, seller):
    r = client.post(
        "/api/lots",
        json={
            "title": "Пробный лот",
            "starting_price": 5000,
            "min_bid_increment": 500,
            "duration_hours": 2,
        },
        headers=seller,
    )
    assert r.status_code == 201
    return r.json()["id"]


def test_exact_bid_boundary_and_sale_only_after_completion(client, session):
    seller = register_and_login(client, "lifecycle_seller@example.com", "seller")
    buyer = register_and_login(client, "lifecycle_buyer@example.com", "buyer")
    lot_id = create_lot(client, seller)

    below = client.post(f"/api/lots/{lot_id}/bids", json={"amount": 5499}, headers=buyer)
    assert below.status_code == 400

    exact = client.post(f"/api/lots/{lot_id}/bids", json={"amount": 5500}, headers=buyer)
    assert exact.status_code == 201
    assert client.get("/api/reports/sales").json() == []

    # Force expiration in the TEST DB only, not the live application database.
    lot = session.get(Lot, lot_id)
    lot.end_time = utc_now_naive()  # current time is expired as soon as checked
    session.commit()

    r = client.get(f"/api/lots/{lot_id}")
    assert r.status_code == 200
    assert r.json()["status"] == "COMPLETED"
    sales = client.get("/api/reports/sales").json()
    assert len(sales) == 1
    assert sales[0]["lot_id"] == lot_id
    assert sales[0]["final_price"] == 5500

    # Repeated GET must not create another sale.
    client.get(f"/api/lots/{lot_id}")
    assert len(client.get("/api/reports/sales").json()) == 1
    denied = client.post(f"/api/lots/{lot_id}/bids", json={"amount": 6000}, headers=buyer)
    assert denied.status_code == 400


def test_invalid_token_and_missing_lot(client):
    r = client.post(
        "/api/lots/987654/bids",
        json={"amount": 20},
        headers={"Authorization": "Bearer invalid.jwt.token"},
    )
    assert r.status_code == 401
    buyer = register_and_login(client, "nonexistent@example.com", "buyer")
    r = client.post("/api/lots/987654/bids", json={"amount": 20}, headers=buyer)
    assert r.status_code == 404
