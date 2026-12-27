import asyncio
from dataclasses import asdict

from services.cmdb.bll.cmdb_errors import ConfigurationItemNotFound
from services.cmdb.bll.dtos.configuration_item_dtos import ConfigurationItemDto, ConfigurationItemWithOwnerDto

def _ci_key(ci_id: int) -> str:
    return f"cmdb:ci:{ci_id}"

def _ci_with_owner_key(ci_id: int) -> str:
    return f"cmdb:ci_with_owner:{ci_id}"

def _related_cis_key(ci_id: int) -> str:
    return f"cmdb:related_cis:{ci_id}"

def _audit_snapshot(ci) -> dict:
    return {"name": ci.name, "ci_type": ci.ci_type, "environment": ci.environment}

class CmdbService:
    def __init__(self, database_context, cmdb_repository, cache, publish_event, get_user_by_id, record_audit_event):
        self._database_context = database_context
        self._cmdb_repository = cmdb_repository
        self._cache = cache
        self._publish_event = publish_event
        self._get_user_by_id = get_user_by_id
        self._record_audit_event = record_audit_event

    async def create_ci(
        self,
        name: str,
        ci_type: str,
        environment: str,
        owner_team_id: int | None,
        owner_user_id: int | None,
        actor_user_id: int | None,
        actor_email: str | None,
    ) -> ConfigurationItemDto:
        async with self._database_context() as db:
            ci = ConfigurationItemDto.from_model(
                await self._cmdb_repository.create_ci_in_db(
                    db, name, ci_type, environment, owner_team_id, owner_user_id
                )
            )

        await self._publish_ci_created(ci)
        await self._record_audit_event(
            actor_user_id, actor_email, "ci.created", "ci", ci.id, before=None, after=_audit_snapshot(ci)
        )
        return ci

    async def get_ci(self, ci_id: int) -> ConfigurationItemDto:
        cached = await self._read_cache(_ci_key(ci_id))
        if cached is not None:
            return ConfigurationItemDto(**cached)

        ci = await self._load_ci(ci_id)
        await self._write_cache(_ci_key(ci_id), asdict(ci))
        return ci

    async def list_cis(self) -> list[ConfigurationItemDto]:
        async with self._database_context() as db:
            return [ConfigurationItemDto.from_model(ci) for ci in await self._cmdb_repository.get_all_cis_from_db(db)]

    async def create_relationship(self, source_ci_id: int, target_ci_id: int, relationship_type: str):
        async with self._database_context() as db:
            relationship = await self._cmdb_repository.create_relationship_in_db(
                db, source_ci_id, target_ci_id, relationship_type
            )

        await self._clear_cache(_related_cis_key(source_ci_id), _related_cis_key(target_ci_id))
        await self._record_audit_event(
            None,
            None,
            "ci.relationship_created",
            "ci_relationship",
            relationship.id,
            before=None,
            after={
                "source_ci_id": relationship.source_ci_id,
                "target_ci_id": relationship.target_ci_id,
                "relationship_type": relationship.relationship_type,
            },
        )
        return relationship

    async def get_related_cis(self, ci_id: int) -> list[ConfigurationItemDto]:
        cached = await self._read_cache(_related_cis_key(ci_id))
        if cached is not None:
            return [ConfigurationItemDto(**ci) for ci in cached]

        async with self._database_context() as db:
            related_cis = await self._cmdb_repository.get_related_cis_from_db(db, ci_id)
            cis = [ConfigurationItemDto.from_model(ci) for ci in related_cis]
        await self._write_cache(_related_cis_key(ci_id), [asdict(ci) for ci in cis])
        return cis

    async def get_ci_with_owner(self, ci_id: int) -> ConfigurationItemWithOwnerDto:
        cached = await self._read_cache(_ci_with_owner_key(ci_id))
        if cached is not None:
            return ConfigurationItemWithOwnerDto(**{**cached, "ci": ConfigurationItemDto(**cached["ci"])})

        ci = await self._load_ci(ci_id)
        if ci.owner_user_id is None:
            ci_with_owner = ConfigurationItemWithOwnerDto(ci)
        else:
            owner = await self._get_user_by_id(ci.owner_user_id)
            ci_with_owner = ConfigurationItemWithOwnerDto(ci, owner.name, owner.email)
        await self._write_cache(_ci_with_owner_key(ci_id), asdict(ci_with_owner))
        return ci_with_owner

    async def update_ci(
        self,
        ci_id: int,
        name: str,
        ci_type: str,
        environment: str,
        actor_user_id: int | None,
        actor_email: str | None,
    ) -> ConfigurationItemDto:
        async with self._database_context() as db:
            before = await self._cmdb_repository.get_ci_by_id_from_db(db, ci_id)
            if not before:
                raise ConfigurationItemNotFound(ci_id)
            before_snapshot = _audit_snapshot(before)

            updated = await self._cmdb_repository.update_ci_in_db(db, ci_id, name, ci_type, environment)
            if not updated:
                raise ConfigurationItemNotFound(ci_id)
            ci = ConfigurationItemDto.from_model(updated)

        await self._clear_cache(_ci_key(ci_id), _ci_with_owner_key(ci_id))
        await self._record_audit_event(
            actor_user_id, actor_email, "ci.updated", "ci", ci.id, before=before_snapshot, after=_audit_snapshot(ci)
        )
        return ci

    async def delete_ci(self, ci_id: int, actor_user_id: int | None, actor_email: str | None):
        async with self._database_context() as db:
            before = await self._cmdb_repository.get_ci_by_id_from_db(db, ci_id)
            if not before:
                raise ConfigurationItemNotFound(ci_id)
            before_snapshot = _audit_snapshot(before)

            if not await self._cmdb_repository.delete_ci_from_db(db, ci_id):
                raise ConfigurationItemNotFound(ci_id)

        await self._clear_cache(_ci_key(ci_id), _ci_with_owner_key(ci_id))
        await self._record_audit_event(
            actor_user_id, actor_email, "ci.deleted", "ci", ci_id, before=before_snapshot, after=None
        )

    async def _load_ci(self, ci_id: int) -> ConfigurationItemDto:
        async with self._database_context() as db:
            ci = await self._cmdb_repository.get_ci_by_id_from_db(db, ci_id)
        if not ci:
            raise ConfigurationItemNotFound(ci_id)
        return ConfigurationItemDto.from_model(ci)

    async def _publish_ci_created(self, ci: ConfigurationItemDto):
        message = {"id": ci.id, **_audit_snapshot(ci), "owner_user_id": ci.owner_user_id}
        try:
            await asyncio.to_thread(self._publish_event, "cmdb_events", "ci.created", message)
        except Exception as error:
            print(f"[cmdb_service] could not publish ci.created: {error}")

    async def _read_cache(self, key: str):
        try:
            return await self._cache.get_cached(key)
        except Exception as error:
            print(f"[cmdb_service] could not read the cache: {error}")
            return None

    async def _write_cache(self, key: str, value):
        try:
            await self._cache.set_cached(key, value)
        except Exception as error:
            print(f"[cmdb_service] could not write to the cache: {error}")

    async def _clear_cache(self, *keys: str):
        try:
            for key in keys:
                await self._cache.delete_cached(key)
        except Exception as error:
            print(f"[cmdb_service] could not clear the cache: {error}")
