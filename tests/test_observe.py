import json
from unittest.mock import Mock

import pytest
from pydantic import ValidationError
from sqlalchemy.exc import OperationalError

from src.config import Settings
from src.database import get_db
from src.main import app
from tests.test_categories import get_seller_headers


def test_price_filter(client):
    headers = get_seller_headers(client)
    lot = {"title": "Lot demo", "starting_price": 100, "duration_hours": 2}
    assert client.post("/api/lots", json=lot, headers=headers).status_code == 201
    assert len(client.get("/api/lots?max_price=100").json()) == 1
    assert client.get("/api/lots?max_price=99").json() == []
    assert client.get("/api/lots?max_price=-1").status_code == 422


def test_no_credentials(client, capsys):
    marker = "synthetic-private-marker"
    resp = client.post(
        "/api/lots/1/bids?token=" + marker,
        headers={"Authorization": "Bearer " + marker, "X-Request-ID": marker},
        json={"password": marker},
    )
    output = capsys.readouterr().out
    assert marker not in output
    log = json.loads(output.strip().splitlines()[-1])
    assert log["request_id"] == resp.headers["X-Request-ID"]
    assert log["event"] == "bid"
    assert log["route"] == "/api/lots/{lot_id}/bids"
    assert marker not in client.get("/metrics").text


def test_database_alarm(client, capsys):
    broken = Mock()
    broken.execute.side_effect = OperationalError("SELECT 1", {}, Exception("private_detail"))
    old = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = lambda: broken
    try:
        assert client.get("/health").status_code == 503
        log = capsys.readouterr().out
        assert "database_unavailable" in log and "private_detail" not in log
        assert "auction_ready 0.0" in client.get("/metrics").text
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(old)
    assert client.get("/health").status_code == 200
    assert "auction_ready 1.0" in client.get("/metrics").text


@pytest.mark.unit
def test_config_does_not_log_input():
    marker = "demo-invalid-data-private"
    with pytest.raises(ValidationError) as error:
        Settings(DATABASE_URL=marker)
    assert "DATABASE_URL" in str(error.value)
    assert marker not in str(error.value)
