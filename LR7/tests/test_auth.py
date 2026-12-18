def test_register_user_success(client):
    """Успешная регистрация нового пользователя."""
    payload = {
        "email": "valery@example.com",
        "password": "password123",
        "full_name": "Кондраков Валерий",
        "role": "seller",
    }

    response = client.post("/api/auth/register", json=payload)

    assert response.status_code == 201

    data = response.json()

    assert data["email"] == "valery@example.com"
    assert data["full_name"] == "Кондраков Валерий"
    assert data["role"] == "seller"
    assert "id" in data


def test_register_duplicate_email_fails(client):
    """Повторная регистрация одного email должна возвращать 400."""
    payload = {
        "email": "duplicate@example.com",
        "password": "password123",
        "full_name": "Тестовый Пользователь",
        "role": "buyer",
    }

    first_response = client.post("/api/auth/register", json=payload)
    duplicate_response = client.post("/api/auth/register", json=payload)

    assert first_response.status_code == 201
    assert duplicate_response.status_code == 400
    assert "уже зарегистрирован" in duplicate_response.json()["detail"]


def test_login_success_and_get_token(client):
    """После корректного логина сервер выдаёт JWT."""
    client.post(
        "/api/auth/register",
        json={
            "email": "yusuf@example.com",
            "password": "mypassword",
            "full_name": "Ел Вакил Юсуф",
            "role": "buyer",
        },
    )

    response = client.post(
        "/api/auth/login",
        json={
            "email": "yusuf@example.com",
            "password": "mypassword",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "yusuf@example.com"


def test_get_current_user_with_token(client):
    """JWT позволяет обращаться к защищённому endpoint /api/auth/me."""
    client.post(
        "/api/auth/register",
        json={
            "email": "me@example.com",
            "password": "password123",
            "full_name": "Тестовый Пользователь",
            "role": "buyer",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "me@example.com",
            "password": "password123",
        },
    )

    token = login_response.json()["access_token"]

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["email"] == "me@example.com"


def test_login_rejects_wrong_password_and_me_requires_token(client):
    user = {
        "email": "noaccess@example.com",
        "password": "validpassword",
        "full_name": "Test",
        "role": "buyer",
    }
    assert client.post("/api/auth/register", json=user).status_code == 201
    assert (
        client.post(
            "/api/auth/login", json={"email": user["email"], "password": "badpassword"}
        ).status_code
        == 401
    )
    assert client.get("/api/auth/me").status_code == 401
    assert (
        client.get(
            "/api/auth/me", headers={"Authorization": "Bearer invalid.token.value"}
        ).status_code
        == 401
    )


def test_invalid_registration_email_and_role(client):
    base = {
        "email": "valid@example.com",
        "password": "password123",
        "full_name": "Valid",
        "role": "buyer",
    }
    assert (
        client.post("/api/auth/register", json={**base, "email": "not-an-email"}).status_code == 422
    )
    assert client.post("/api/auth/register", json={**base, "role": "root"}).status_code == 422
