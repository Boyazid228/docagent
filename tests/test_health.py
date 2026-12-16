from unittest.mock import MagicMock

import psycopg
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_ok(monkeypatch):
    monkeypatch.setattr(psycopg, "connect", MagicMock())

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "db": "ok"}


def test_health_db_down(monkeypatch):
    monkeypatch.setattr(
        psycopg,
        "connect",
        MagicMock(side_effect=psycopg.OperationalError("db is down")),
    )

    response = client.get("/health")

    assert response.status_code == 503
    assert response.json() == {"status": "error", "db": "error"}