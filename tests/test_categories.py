"""LR3 feature: lot category is persisted, validated, filtered and visible in API."""


def get_seller_headers(client):
    data = {
        "email": "category_seller@example.com",
        "password": "password123",
        "full_name": "Test Seller",
        "role": "seller",
    }
    assert client.post("/api/auth/register", json=data).status_code == 201
    response = client.post(
        "/api/auth/login", json={"email": data["email"], "password": data["password"]}
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_category_create_filter_and_invalid_value(client):
    headers = get_seller_headers(client)
    lot = {
        "title": "Painted portrait",
        "starting_price": 100,
        "min_bid_increment": 10,
        "duration_hours": 3,
        "category": "art",
    }
    created = client.post("/api/lots", json=lot, headers=headers)
    assert created.status_code == 201
    assert created.json()["category"] == "art"
    assert client.get(f"/api/lots/{created.json()['id']}").json()["category"] == "art"
    assert len(client.get("/api/lots", params={"category": "art"}).json()) == 1
    assert client.get("/api/lots", params={"category": "electronics"}).json() == []

    invalid = client.post("/api/lots", json={**lot, "category": "unapproved"}, headers=headers)
    assert invalid.status_code == 422


def test_omitted_category_defaults_to_other(client):
    headers = get_seller_headers(client)
    response = client.post(
        "/api/lots",
        json={"title": "Old item", "starting_price": 250, "duration_hours": 1},
        headers=headers,
    )
    assert response.status_code == 201
    assert response.json()["category"] == "other"


def test_invalid_lot_parameters_and_missing_auth(client):
    good = {"title": "Valid", "starting_price": 100, "min_bid_increment": 10, "duration_hours": 1}
    assert client.post("/api/lots", json=good).status_code == 401
    headers = get_seller_headers(client)
    for bad in (
        {**good, "starting_price": 0},
        {**good, "min_bid_increment": -1},
        {**good, "duration_hours": 0},
        {**good, "duration_hours": 721},
        {**good, "title": "a"},
    ):
        assert client.post("/api/lots", json=bad, headers=headers).status_code == 422


def test_buyer_cannot_create_lot(client):
    user = {
        "email": "non_seller@example.com",
        "password": "password123",
        "full_name": "Buyer",
        "role": "buyer",
    }
    assert client.post("/api/auth/register", json=user).status_code == 201
    r = client.post("/api/auth/login", json={"email": user["email"], "password": user["password"]})
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
    r = client.post("/api/lots", json={"title": "No sale", "starting_price": 500}, headers=headers)
    assert r.status_code == 403
