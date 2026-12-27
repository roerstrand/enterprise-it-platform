import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace

import pytest

from services.user.bll.password_hashing import hash_password
from shared.security.access_tokens import create_access_token, decode_access_token
from services.user.bll.user_errors import (
    AdminRequired,
    EmailAlreadyRegistered,
    InvalidCredentials,
    InvalidRole,
    UserNotFound,
)
from services.user.bll.user_service import UserService

@asynccontextmanager
async def database_context():
    yield object()

class InMemoryUserRepository:
    def __init__(self, *users):
        self.users = {user.id: user for user in users}

    async def get_user_by_id_from_db(self, db, user_id):
        return self.users.get(user_id)

    async def get_user_by_email_from_db(self, db, email):
        return next((user for user in self.users.values() if user.email == email), None)

    async def create_user_in_db(self, db, name, email, hashed_password, role):
        user = build_user(len(self.users) + 1, email, role, name=name, hashed_password=hashed_password)
        self.users[user.id] = user
        return user

    async def update_user_role_in_db(self, db, user_id, role):
        user = self.users.get(user_id)
        if user:
            user.role = role
        return user

    async def any_admin_exists_from_db(self, db):
        return any(user.role == "admin" for user in self.users.values())

def build_user(user_id, email, role, name="User", hashed_password=""):
    return SimpleNamespace(id=user_id, name=name, email=email, role=role, hashed_password=hashed_password)

def build_service(*users):
    return UserService(database_context, InMemoryUserRepository(*users))

def token_for(role):
    return create_access_token({"sub": "1", "email": "user@test.com", "role": role})

@pytest.fixture(autouse=True)
def secret_key(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "test-secret-key")

def test_register_user_always_becomes_viewer_with_hashed_password():
    user = asyncio.run(build_service().register_user("Anna", "anna@test.com", "secret"))

    assert user.role == "viewer"
    assert user.hashed_password != "secret"

def test_register_user_with_registered_email_is_rejected():
    service = build_service(build_user(1, "anna@test.com", "viewer"))

    with pytest.raises(EmailAlreadyRegistered):
        asyncio.run(service.register_user("Anna", "anna@test.com", "secret"))

def test_register_user_is_rejected_when_the_database_finds_a_duplicate():
    service = build_service()

    async def no_user_is_created(*args, **kwargs):
        return None

    service._user_repository.create_user_in_db = no_user_is_created

    with pytest.raises(EmailAlreadyRegistered):
        asyncio.run(service.register_user("Anna", "anna@test.com", "secret"))

def test_get_user_that_does_not_exist_is_rejected():
    with pytest.raises(UserNotFound):
        asyncio.run(build_service().get_user(99))

def test_log_in_returns_token_with_id_and_role():
    service = build_service(build_user(7, "anna@test.com", "operator", hashed_password=hash_password("secret")))

    claims = decode_access_token(asyncio.run(service.log_in("anna@test.com", "secret")))

    assert (claims["sub"], claims["role"]) == ("7", "operator")

@pytest.mark.parametrize(("email", "password"), [("anna@test.com", "wrong"), ("unknown@test.com", "secret")])
def test_log_in_with_wrong_email_or_password_is_rejected(email, password):
    service = build_service(build_user(7, "anna@test.com", "operator", hashed_password=hash_password("secret")))

    with pytest.raises(InvalidCredentials):
        asyncio.run(service.log_in(email, password))

def test_change_role_as_admin_updates_the_role():
    service = build_service(build_user(1, "admin@test.com", "admin"), build_user(2, "anna@test.com", "viewer"))

    user = asyncio.run(service.change_role(2, "operator", token_for("admin")))

    assert user.role == "operator"

@pytest.mark.parametrize("caller_role", ["operator", "viewer"])
def test_change_role_as_operator_or_viewer_is_rejected(caller_role):
    service = build_service(build_user(1, "admin@test.com", "admin"))

    with pytest.raises(AdminRequired):
        asyncio.run(service.change_role(1, "viewer", token_for(caller_role)))

def test_change_role_without_token_is_rejected():
    service = build_service(build_user(1, "admin@test.com", "admin"))

    with pytest.raises(AdminRequired):
        asyncio.run(service.change_role(1, "viewer", ""))

def test_change_role_without_token_is_allowed_until_the_first_admin_exists():
    service = build_service(build_user(1, "anna@test.com", "viewer"))

    assert asyncio.run(service.change_role(1, "admin", "")).role == "admin"

def test_change_role_to_unknown_role_is_rejected():
    with pytest.raises(InvalidRole):
        asyncio.run(build_service().change_role(1, "owner", token_for("admin")))
