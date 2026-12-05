def test_create_and_list_lot(client):
    """
    Проверяет создание аукционного лота
    и его появление в общем списке.
    """

    register_response = client.post(
        "/api/auth/register",
        json={
            "email": "seller@example.com",
            "password": "pass123",
            "full_name": "Продавец 1",
            "role": "seller",
        },
    )

    assert register_response.status_code == 201

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "seller@example.com",
            "password": "pass123",
        },
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    headers = {
        "Authorization": f"Bearer {token}",
    }

    lot_payload = {
        "title": "Ретро гитара 1975",
        "description": "Коллекционный инструмент",
        "starting_price": 10000.0,
        "min_bid_increment": 1000.0,
        "duration_hours": 12,
    }

    create_response = client.post(
        "/api/lots",
        json=lot_payload,
        headers=headers,
    )

    assert create_response.status_code == 201

    lot = create_response.json()

    assert lot["title"] == "Ретро гитара 1975"
    assert lot["current_price"] == 10000.0
    assert lot["status"] == "ACTIVE"

    list_response = client.get("/api/lots")

    assert list_response.status_code == 200

    lots = list_response.json()

    assert len(lots) == 1
    assert lots[0]["title"] == "Ретро гитара 1975"
