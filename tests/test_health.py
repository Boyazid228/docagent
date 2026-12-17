from unittest.mock import MagicMock

import psycopg


def test_health_ok(client, monkeypatch):
    monkeypatch.setattr(psycopg, "connect", MagicMock())

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "db": "ok"}


def test_health_db_down(client, monkeypatch):
    monkeypatch.setattr(
        psycopg,
        "connect",
        MagicMock(side_effect=psycopg.OperationalError("db is down")),
    )

    response = client.get("/health")

    assert response.status_code == 503
    assert response.json() == {"status": "error", "db": "error"}
