def test_bidding_domain_rules(client):
    """
    Проверяет основные правила аукциона:
    - продавец не может ставить на свой лот;
    - слишком маленькая ставка отклоняется;
    - корректная ставка принимается;
    - текущая цена обновляется.
    """

    # Продавец
    client.post(
        "/api/auth/register",
        json={
            "email": "seller_bid@example.com",
            "password": "pass123",
            "full_name": "Продавец",
            "role": "seller",
        },
    )

    seller_login = client.post(
        "/api/auth/login",
        json={
            "email": "seller_bid@example.com",
            "password": "pass123",
        },
    )

    seller_token = seller_login.json()["access_token"]

    # Покупатель
    client.post(
        "/api/auth/register",
        json={
            "email": "buyer1@example.com",
            "password": "pass123",
            "full_name": "Покупатель 1",
            "role": "buyer",
        },
    )

    buyer_login = client.post(
        "/api/auth/login",
        json={
            "email": "buyer1@example.com",
            "password": "pass123",
        },
    )

    buyer_token = buyer_login.json()["access_token"]

    # Создание лота
    lot_response = client.post(
        "/api/lots",
        json={
            "title": "Игровая приставка",
            "starting_price": 5000.0,
            "min_bid_increment": 500.0,
            "duration_hours": 24,
        },
        headers={
            "Authorization": f"Bearer {seller_token}",
        },
    )

    assert lot_response.status_code == 201

    lot_id = lot_response.json()["id"]

    # Продавец не может ставить на собственный лот
    seller_bid_response = client.post(
        f"/api/lots/{lot_id}/bids",
        json={
            "amount": 6000.0,
        },
        headers={
            "Authorization": f"Bearer {seller_token}",
        },
    )

    assert seller_bid_response.status_code == 400
    assert "не может делать ставки" in seller_bid_response.json()["detail"]

    # Слишком низкая ставка
    low_bid_response = client.post(
        f"/api/lots/{lot_id}/bids",
        json={
            "amount": 4000.0,
        },
        headers={
            "Authorization": f"Bearer {buyer_token}",
        },
    )

    assert low_bid_response.status_code == 400
    assert "должна быть не менее" in low_bid_response.json()["detail"]

    # Корректная ставка
    valid_bid_response = client.post(
        f"/api/lots/{lot_id}/bids",
        json={
            "amount": 5500.0,
        },
        headers={
            "Authorization": f"Bearer {buyer_token}",
        },
    )

    assert valid_bid_response.status_code == 201
    assert valid_bid_response.json()["amount"] == 5500.0

    # Цена лота должна обновиться
    lot_response = client.get(f"/api/lots/{lot_id}")

    assert lot_response.status_code == 200
    assert lot_response.json()["current_price"] == 5500.0
