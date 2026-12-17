import pytest
from fastapi.testclient import TestClient
import psycopg

from app.db import init_db
from app.config import Settings, get_settings
from app.main import app


@pytest.fixture
def client():
    app.dependency_overrides[get_settings] = lambda: Settings(
        database_url="postgresql://test:test@localhost/test"
    )
    yield TestClient(app)
    app.dependency_overrides.clear()




TEST_DB_URL = "postgresql://docagent:docagent@localhost:5434/docagent_test"

FAKE_VECTORS = {
    "vacation": [1.0] + [0.0] * 1023,
    "salary": [0.0, 1.0] + [0.0] * 1022,
}


def fake_embed(texts):
    return [FAKE_VECTORS[t] for t in texts]


@pytest.fixture
def db_client(monkeypatch):
    init_db(TEST_DB_URL, 1024)                     
    with psycopg.connect(TEST_DB_URL) as conn:
        conn.execute("TRUNCATE chunks")             
    monkeypatch.setattr("app.main.embed", fake_embed) 
    app.dependency_overrides[get_settings] = lambda: Settings(database_url=TEST_DB_URL)
    yield TestClient(app)
    app.dependency_overrides.clear()