import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace

import pytest

from services.cmdb.bll.cmdb_errors import ConfigurationItemNotFound
from services.cmdb.bll.cmdb_service import CmdbService

ACTOR = {"actor_user_id": 1, "actor_email": "admin@test.com"}

@asynccontextmanager
async def database_context():
    yield object()

def build_ci(ci_id=1, name="db-01", owner_user_id=None):
    return SimpleNamespace(
        id=ci_id, name=name, ci_type="database", environment="production", owner_team_id=None, owner_user_id=owner_user_id
    )

class InMemoryCmdbRepository:
    def __init__(self, *cis):
        self.cis = {ci.id: ci for ci in cis}
        self.reads = 0

    async def create_ci_in_db(self, db, name, ci_type, environment, owner_team_id, owner_user_id):
        ci = build_ci(len(self.cis) + 1, name, owner_user_id)
        self.cis[ci.id] = ci
        return ci

    async def get_ci_by_id_from_db(self, db, ci_id):
        self.reads += 1
        return self.cis.get(ci_id)

    async def update_ci_in_db(self, db, ci_id, name, ci_type, environment):
        self.cis[ci_id].name = name
        return self.cis[ci_id]

    async def delete_ci_from_db(self, db, ci_id):
        return self.cis.pop(ci_id, None) is not None

class InMemoryCache:
    def __init__(self):
        self.values = {}

    async def get_cached(self, key):
        return self.values.get(key)

    async def set_cached(self, key, value):
        self.values[key] = value

    async def delete_cached(self, key):
        self.values.pop(key, None)

class UnavailableCache:
    async def get_cached(self, key):
        raise ConnectionError("Redis is down")

    set_cached = delete_cached = lambda self, *args: self.get_cached(None)

class Harness:
    def __init__(self, *cis, cache=None, publish_error=None):
        self.repository = InMemoryCmdbRepository(*cis)
        self.published = []
        self.audited = []
        self.publish_error = publish_error
        self.service = CmdbService(
            database_context, self.repository, cache or InMemoryCache(), self.publish, self.get_user, self.record
        )

    def publish(self, exchange, routing_key, message):
        if self.publish_error:
            raise self.publish_error
        self.published.append((exchange, routing_key, message))

    async def get_user(self, user_id):
        return SimpleNamespace(name=f"User {user_id}", email=f"user{user_id}@test.com")

    async def record(self, actor_user_id, actor_email, action, entity_type, entity_id, before=None, after=None):
        self.audited.append((actor_user_id, action, entity_id, before, after))

def snapshot(name):
    return {"name": name, "ci_type": "database", "environment": "production"}

def test_create_ci_publishes_the_event_and_records_it():
    harness = Harness()

    asyncio.run(harness.service.create_ci("db-01", "database", "production", None, 4, **ACTOR))

    assert harness.published == [("cmdb_events", "ci.created", {"id": 1, **snapshot("db-01"), "owner_user_id": 4})]
    assert harness.audited == [(1, "ci.created", 1, None, snapshot("db-01"))]

def test_create_ci_succeeds_when_the_broker_and_cache_are_down():
    harness = Harness(cache=UnavailableCache(), publish_error=ConnectionError("RabbitMQ is down"))

    ci = asyncio.run(harness.service.create_ci("db-01", "database", "production", None, None, **ACTOR))

    assert ci.id == 1
    assert len(harness.audited) == 1

def test_get_ci_reads_the_database_once():
    harness = Harness(build_ci())

    first = asyncio.run(harness.service.get_ci(1))
    second = asyncio.run(harness.service.get_ci(1))

    assert first == second
    assert harness.repository.reads == 1

def test_get_ci_reads_the_database_when_the_cache_is_down():
    assert asyncio.run(Harness(build_ci(), cache=UnavailableCache()).service.get_ci(1)).name == "db-01"

def test_get_ci_that_does_not_exist_is_rejected_with_its_id():
    with pytest.raises(ConfigurationItemNotFound, match="CI 99 not found"):
        asyncio.run(Harness().service.get_ci(99))

def test_get_ci_with_owner_is_the_same_from_the_cache():
    harness = Harness(build_ci(owner_user_id=4))

    first = asyncio.run(harness.service.get_ci_with_owner(1))
    second = asyncio.run(harness.service.get_ci_with_owner(1))

    assert (first.ci.name, first.owner_name, first.owner_email) == ("db-01", "User 4", "user4@test.com")
    assert first == second

def test_get_ci_with_owner_without_owner_has_empty_owner_fields():
    ci_with_owner = asyncio.run(Harness(build_ci()).service.get_ci_with_owner(1))

    assert (ci_with_owner.owner_name, ci_with_owner.owner_email) == ("", "")

def test_update_ci_records_both_versions_and_clears_the_cache():
    harness = Harness(build_ci())
    asyncio.run(harness.service.get_ci(1))

    asyncio.run(harness.service.update_ci(1, "db-02", "database", "production", **ACTOR))

    assert harness.audited == [(1, "ci.updated", 1, snapshot("db-01"), snapshot("db-02"))]
    assert asyncio.run(harness.service.get_ci(1)).name == "db-02"

def test_delete_ci_records_the_deleted_item():
    harness = Harness(build_ci())

    asyncio.run(harness.service.delete_ci(1, **ACTOR))

    assert harness.audited == [(1, "ci.deleted", 1, snapshot("db-01"), None)]

def test_update_and_delete_of_a_missing_ci_are_rejected_without_audit():
    harness = Harness()

    with pytest.raises(ConfigurationItemNotFound):
        asyncio.run(harness.service.update_ci(99, "db-02", "database", "production", **ACTOR))
    with pytest.raises(ConfigurationItemNotFound):
        asyncio.run(harness.service.delete_ci(99, **ACTOR))
    assert harness.audited == []
