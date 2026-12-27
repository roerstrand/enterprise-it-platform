import os
import json
import grpc
from shared.protos import audit_pb2
from shared.protos import audit_pb2_grpc

AUDIT_SERVICE_ADDR = os.getenv("AUDIT_SERVICE_ADDR", "localhost:50055")

_stub = None

def _get_stub():
    global _stub
    if _stub is None:
        channel = grpc.aio.insecure_channel(AUDIT_SERVICE_ADDR)
        _stub = audit_pb2_grpc.AuditServiceStub(channel)
    return _stub

async def record_audit_event(
    actor_user_id: int | None,
    actor_email: str | None,
    action: str,
    entity_type: str,
    entity_id,
    before: dict | None = None,
    after: dict | None = None,
):
    # Best-effort: revisionsloggning ska aldrig kunna få en business-mutation att misslyckas
    # om audit-servicen är nere. Fel loggas bara till stdout, precis som AI-anropen i Incident-tjänsten.
    try:
        await _get_stub().RecordAuditEvent(audit_pb2.RecordAuditEventRequest(
            actor_user_id=actor_user_id or 0,
            actor_email=actor_email or "",
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id),
            before_json=json.dumps(before) if before is not None else "",
            after_json=json.dumps(after) if after is not None else "",
        ))
    except grpc.RpcError as e:
        print(f"[audit_event_recorder] failed to record audit event ({action} {entity_type}#{entity_id}): {e.code()} {e.details()}")
