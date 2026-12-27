import pytest

from routers import demo

CI_BODY = {"name": "web-01", "ci_type": "server", "environment": "production"}


@pytest.fixture
def created_owner_ids(monkeypatch):
    owner_ids = []

    async def fake_create_ci(name, ci_type, environment, owner_user_id, actor_user_id, actor_email):
        owner_ids.append(owner_user_id)
        return {}

    monkeypatch.setattr(demo, "create_ci", fake_create_ci)
    return owner_ids


def test_create_ci_without_owner_uses_logged_in_user(client, auth_header, created_owner_ids):
    client.post("/demo/api/cis", json=CI_BODY, headers=auth_header("admin"))

    assert created_owner_ids == [1]


def test_create_ci_with_owner_keeps_chosen_owner(client, auth_header, created_owner_ids):
    client.post("/demo/api/cis", json={**CI_BODY, "owner_user_id": 2}, headers=auth_header("admin"))

    assert created_owner_ids == [2]
