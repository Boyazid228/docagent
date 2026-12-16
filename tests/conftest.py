
import pytest
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.main import app


@pytest.fixture
def client():
    app.dependency_overrides[get_settings] = lambda: Settings(
        database_url="postgresql://test:test@localhost/test"
    )
    yield TestClient(app)
    app.dependency_overrides.clear()