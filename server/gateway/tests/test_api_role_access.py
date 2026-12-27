import pytest
from jose import jwt

from shared.security.access_tokens import ALGORITHM, create_access_token

CI_BODY = {"name": "web-01", "ci_type": "application", "environment": "production"}

MANAGE_ENDPOINTS = [
    ("post", "/demo/api/cis", CI_BODY, "configuration_items.create_ci"),
    ("delete", "/demo/api/incidents/1", None, "incidents.delete_incident"),
    ("post", "/demo/api/changes/1/approve", None, "changes.approve_change"),
]

ADMIN_ENDPOINTS = [
    ("get", "/demo/api/audit", None, "audit_events.list_audit_events"),
    ("put", "/demo/api/users/2/role", {"role": "operator"}, "users.update_user_role"),
]

USERS = [
    {"id": 1, "name": "Admin User", "email": "admin@test.com", "role": "admin"},
    {"id": 2, "name": "Viewer User", "email": "viewer@test.com", "role": "viewer"},
]

def stub_grpc_call(monkeypatch, function_name, result=None):
    calls = []

    async def fake(*args, **kwargs):
        calls.append(args)
        return {} if result is None else result

    monkeypatch.setattr(f"gateway.api.{function_name}", fake)
    return calls

@pytest.mark.parametrize("role", ["admin", "operator"])
@pytest.mark.parametrize(("method", "path", "body", "grpc_function"), MANAGE_ENDPOINTS)
def test_manage_endpoint_as_admin_or_operator_reaches_service(
    client, auth_header, monkeypatch, role, method, path, body, grpc_function
):
    calls = stub_grpc_call(monkeypatch, grpc_function)

    response = client.request(method, path, json=body, headers=auth_header(role))

    assert response.status_code == 200
    assert len(calls) == 1

@pytest.mark.parametrize(("method", "path", "body", "grpc_function"), MANAGE_ENDPOINTS)
def test_manage_endpoint_as_viewer_is_forbidden(client, auth_header, monkeypatch, method, path, body, grpc_function):
    calls = stub_grpc_call(monkeypatch, grpc_function)

    response = client.request(method, path, json=body, headers=auth_header("viewer"))

    assert response.status_code == 403
    assert calls == []

@pytest.mark.parametrize(("method", "path", "body", "grpc_function"), ADMIN_ENDPOINTS)
def test_admin_endpoint_as_admin_reaches_service(client, auth_header, monkeypatch, method, path, body, grpc_function):
    calls = stub_grpc_call(monkeypatch, grpc_function)

    response = client.request(method, path, json=body, headers=auth_header("admin"))

    assert response.status_code == 200
    assert len(calls) == 1

@pytest.mark.parametrize("role", ["operator", "viewer"])
@pytest.mark.parametrize(("method", "path", "body", "grpc_function"), ADMIN_ENDPOINTS)
def test_admin_endpoint_as_operator_or_viewer_is_forbidden(
    client, auth_header, monkeypatch, role, method, path, body, grpc_function
):
    calls = stub_grpc_call(monkeypatch, grpc_function)

    response = client.request(method, path, json=body, headers=auth_header(role))

    assert response.status_code == 403
    assert calls == []

def test_protected_endpoint_without_token_is_unauthorized(client):
    assert client.get("/demo/api/me").status_code == 401

def test_protected_endpoint_with_token_signed_by_another_key_is_unauthorized(client):
    token = jwt.encode({"sub": "1", "email": "admin@test.com", "role": "admin"}, "another-key", algorithm=ALGORITHM)

    response = client.get("/demo/api/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401

def test_protected_endpoint_with_token_without_role_is_unauthorized(client):
    token = create_access_token({"sub": "1", "email": "admin@test.com"})

    response = client.get("/demo/api/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401


def test_list_users_as_admin_includes_email_and_role(client, auth_header, monkeypatch):
    stub_grpc_call(monkeypatch, "users.list_users", result=USERS)

    response = client.get("/demo/api/users", headers=auth_header("admin"))

    assert response.json() == USERS


@pytest.mark.parametrize("role", ["operator", "viewer"])
def test_list_users_as_operator_or_viewer_hides_email_and_role(client, auth_header, monkeypatch, role):
    stub_grpc_call(monkeypatch, "users.list_users", result=USERS)

    response = client.get("/demo/api/users", headers=auth_header(role))

    assert response.json() == [{"id": 1, "name": "Admin User"}, {"id": 2, "name": "Viewer User"}]