import asyncio
from contextlib import asynccontextmanager

from services.audit.bll.audit_service import AuditService

DATABASE_SESSION = object()

@asynccontextmanager
async def database_context():
    yield DATABASE_SESSION

class InMemoryAuditRepository:
    def __init__(self):
        self.calls = []

    async def create_audit_event_in_db(self, db, **event):
        self.calls.append((db, event))

    async def list_audit_events_from_db(self, db, **audit_filter):
        self.calls.append((db, audit_filter))
        return ["event"]

def test_record_audit_event_stores_the_event():
    repository = InMemoryAuditRepository()
    event = {
        "actor_user_id": 1,
        "actor_email": "admin@test.com",
        "action": "delete",
        "entity_type": "incident",
        "entity_id": "7",
        "before_json": "{}",
        "after_json": None,
    }

    asyncio.run(AuditService(database_context, repository).record_audit_event(**event))

    assert repository.calls == [(DATABASE_SESSION, event)]

def test_list_audit_events_without_limit_returns_at_most_200():
    repository = InMemoryAuditRepository()

    events = asyncio.run(AuditService(database_context, repository).list_audit_events())

    assert events == ["event"]
    assert repository.calls[0][1]["limit"] == 200

def test_list_audit_events_passes_the_filter_on():
    repository = InMemoryAuditRepository()
    audit_filter = {"entity_type": "incident", "entity_id": "7", "action": "delete", "limit": 5}

    asyncio.run(AuditService(database_context, repository).list_audit_events(**audit_filter))

    assert repository.calls == [(DATABASE_SESSION, audit_filter)]
