import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace

from shared.protos import audit_pb2
from services.audit.grpc_api.audit_servicer import AuditServiceServicer

class RecordingAuditService:
    def __init__(self, events=()):
        self.events = events
        self.received = None

    async def record_audit_event(self, **event):
        self.received = event

    async def list_audit_events(self, **audit_filter):
        self.received = audit_filter
        return self.events

def test_record_audit_event_turns_empty_fields_into_none():
    service = RecordingAuditService()
    request = audit_pb2.RecordAuditEventRequest(action="create", entity_type="ci", entity_id="3")

    asyncio.run(AuditServiceServicer(service).RecordAuditEvent(request, None))

    assert service.received == {
        "actor_user_id": None,
        "actor_email": None,
        "action": "create",
        "entity_type": "ci",
        "entity_id": "3",
        "before_json": None,
        "after_json": None,
    }

def test_list_audit_events_returns_every_field():
    event = SimpleNamespace(
        id=4,
        timestamp=datetime(2026, 12, 27, 12, 0, tzinfo=timezone.utc),
        actor_user_id=None,
        actor_email="admin@test.com",
        action="update",
        entity_type="ci",
        entity_id="3",
        before_json=None,
        after_json="{}",
    )
    service = RecordingAuditService([event])

    response = asyncio.run(AuditServiceServicer(service).ListAuditEvents(audit_pb2.ListAuditEventsRequest(), None))

    assert response.events[0] == audit_pb2.AuditEvent(
        id=4,
        timestamp="2026-12-27T12:00:00+00:00",
        actor_user_id=0,
        actor_email="admin@test.com",
        action="update",
        entity_type="ci",
        entity_id="3",
        before_json="",
        after_json="{}",
    )
    assert service.received == {"entity_type": None, "entity_id": None, "action": None, "limit": None}
