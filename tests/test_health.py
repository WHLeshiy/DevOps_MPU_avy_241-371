def test_health_check_returns_200_and_ok(client):
    """
    Тестирование служебного адреса проверки работоспособности сервиса (/health).
    """
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "timestamp" in data
    assert data["database"] == "connected"

