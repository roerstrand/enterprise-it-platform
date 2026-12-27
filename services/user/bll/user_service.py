import asyncio

from services.user.bll.password_hashing import hash_password, verify_password
from shared.security.access_tokens import create_access_token, decode_access_token
from shared.security.roles import ROLES
from services.user.bll.user_errors import (
    AdminRequired,
    EmailAlreadyRegistered,
    InvalidCredentials,
    InvalidRole,
    UserNotFound,
)

SELF_REGISTERED_ROLE = "viewer"

class UserService:
    def __init__(self, database_context, user_repository):
        self._database_context = database_context
        self._user_repository = user_repository

    async def list_users(self):
        async with self._database_context() as db:
            return await self._user_repository.get_all_users_from_db(db)

    async def get_user(self, user_id: int):
        async with self._database_context() as db:
            user = await self._user_repository.get_user_by_id_from_db(db, user_id)
        if not user:
            raise UserNotFound(user_id)
        return user

    async def register_user(self, name: str, email: str, password: str):
        hashed_password = await asyncio.to_thread(hash_password, password)
        async with self._database_context() as db:
            if await self._user_repository.get_user_by_email_from_db(db, email):
                raise EmailAlreadyRegistered(email)
            user = await self._user_repository.create_user_in_db(
                db, name, email, hashed_password, role=SELF_REGISTERED_ROLE
            )
        if not user:
            raise EmailAlreadyRegistered(email)
        return user

    async def log_in(self, email: str, password: str) -> str:
        async with self._database_context() as db:
            user = await self._user_repository.get_user_by_email_from_db(db, email)
        if not user or not await asyncio.to_thread(verify_password, password, user.hashed_password):
            raise InvalidCredentials()
        return create_access_token({"sub": str(user.id), "email": user.email, "role": user.role})

    async def change_role(self, user_id: int, role: str, caller_token: str):
        if role not in ROLES:
            raise InvalidRole(role, ROLES)
        async with self._database_context() as db:
            if await self._user_repository.any_admin_exists_from_db(db) and not self._is_admin(caller_token):
                raise AdminRequired()
            user = await self._user_repository.update_user_role_in_db(db, user_id, role)
        if not user:
            raise UserNotFound(user_id)
        return user

    @staticmethod
    def _is_admin(token: str) -> bool:
        claims = decode_access_token(token) if token else None
        return claims is not None and claims.get("role") == "admin"
