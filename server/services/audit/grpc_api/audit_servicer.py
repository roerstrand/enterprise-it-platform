from shared.observability.grpc_metrics import track_grpc_metrics
from shared.protos import audit_pb2, audit_pb2_grpc
from services.audit.bll.audit_service import AuditService

def _to_event_response(event):
    return audit_pb2.AuditEvent(
        id=event.id,
        timestamp=event.timestamp.isoformat(),
        actor_user_id=event.actor_user_id or 0,
        actor_email=event.actor_email or "",
        action=event.action,
        entity_type=event.entity_type,
        entity_id=event.entity_id,
        before_json=event.before_json or "",
        after_json=event.after_json or "",
    )

class AuditServiceServicer(audit_pb2_grpc.AuditServiceServicer):
    def __init__(self, audit_service: AuditService):
        self._audit_service = audit_service

    @track_grpc_metrics("audit")
    async def RecordAuditEvent(self, request, context):
        await self._audit_service.record_audit_event(
            actor_user_id=request.actor_user_id or None,
            actor_email=request.actor_email or None,
            action=request.action,
            entity_type=request.entity_type,
            entity_id=request.entity_id,
            before_json=request.before_json or None,
            after_json=request.after_json or None,
        )
        return audit_pb2.Empty()

    @track_grpc_metrics("audit")
    async def ListAuditEvents(self, request, context):
        events = await self._audit_service.list_audit_events(
            entity_type=request.entity_type or None,
            entity_id=request.entity_id or None,
            action=request.action or None,
            limit=request.limit or None,
        )
        return audit_pb2.AuditEventList(events=[_to_event_response(event) for event in events])
