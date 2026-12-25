import psycopg
import pytest
from fastapi.testclient import TestClient

from app.batcher import EmbeddingBatcher
from app.config import Settings, get_settings
from app.db import create_pool, init_db
from app.main import app, get_batcher, get_pool


@pytest.fixture
def client():
    app.dependency_overrides[get_settings] = lambda: Settings(
        database_url="postgresql://test:test@localhost/test"
    )
    app.dependency_overrides[get_pool] = lambda: None
    app.dependency_overrides[get_batcher] = lambda: None
    yield TestClient(app)
    app.dependency_overrides.clear()


TEST_DB_URL = "postgresql://docagent:docagent@localhost:5434/docagent_test"

FAKE_VECTORS = {
    "vacation": [1.0] + [0.0] * 1023,
    "salary": [0.0, 1.0] + [0.0] * 1022,
}


def fake_embed(texts):
    return [FAKE_VECTORS.get(t, [0.0] * 1023 + [1.0]) for t in texts]


@pytest.fixture
def db_client(monkeypatch):
    init_db(TEST_DB_URL, 1024)
    with psycopg.connect(TEST_DB_URL) as conn:
        conn.execute("TRUNCATE chunks")
    monkeypatch.setattr("app.main.embed", fake_embed)
    pool = create_pool(TEST_DB_URL)
    app.dependency_overrides[get_pool] = lambda: pool
    batcher = EmbeddingBatcher(fake_embed)
    batcher.start()
    app.dependency_overrides[get_batcher] = lambda: batcher
    yield TestClient(app)
    app.dependency_overrides.clear()
    batcher.stop()
    pool.close()
