import pytest
from fastapi.testclient import TestClient

from auth.security import create_access_token
from main import app

@pytest.fixture(autouse=True)
def secret_key(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "test-secret-key")

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def auth_header():
    def build(role):
        token = create_access_token({"sub": "1", "email": f"{role}@test.com", "role": role})
        return {"Authorization": f"Bearer {token}"}

    return build
