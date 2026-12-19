import pytest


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


@pytest.mark.unit
def test_version(client, monkeypatch):
    monkeypatch.setenv("APP_VERSION", "a" * 40)
    response = client.get("/version")
    assert response.status_code == 200
    assert response.json() == {"version": "a" * 40}


@pytest.mark.unit
def test_local_version(client, monkeypatch):
    monkeypatch.delenv("APP_VERSION", raising=False)
    assert client.get("/version").json() == {"version": "local"}





@pytest.mark.unit
def test_application_info(client):
    response = client.get("/api/info")
    assert response.status_code == 200
    assert response.json() == {
        "name": "Auction Platform",
        "status": "ok",
        "features": ["lots", "bids", "auth"],
    }