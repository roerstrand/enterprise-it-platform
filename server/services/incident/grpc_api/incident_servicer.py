from datetime import datetime

import grpc

from shared.observability.grpc_metrics import track_grpc_metrics
from shared.protos import incident_pb2, incident_pb2_grpc
from services.incident.bll.incident_errors import (
    AssigneeLookupUnavailable,
    AssigneeNotFound,
    IncidentNotFound,
    InvalidSuggestedSeverity,
)
from services.incident.bll.incident_lifecycle import InvalidSeverity, InvalidStatusTransition
from services.incident.bll.incident_service import IncidentService

STATUS_CODES = {
    IncidentNotFound: grpc.StatusCode.NOT_FOUND,
    InvalidSeverity: grpc.StatusCode.INVALID_ARGUMENT,
    InvalidSuggestedSeverity: grpc.StatusCode.FAILED_PRECONDITION,
    InvalidStatusTransition: grpc.StatusCode.FAILED_PRECONDITION,
    AssigneeNotFound: grpc.StatusCode.INVALID_ARGUMENT,
    AssigneeLookupUnavailable: grpc.StatusCode.UNAVAILABLE,
}
INCIDENT_ERRORS = tuple(STATUS_CODES)

def _set_error(context, error):
    context.set_code(STATUS_CODES[type(error)])
    context.set_details(str(error))

def _to_iso(value: datetime | None) -> str:
    return value.isoformat() if value else ""

def _parse_iso(value: str) -> datetime | None:
    try:
        return datetime.fromisoformat(value) if value else None
    except ValueError:
        return None

def _read_actor(request) -> dict:
    return {"actor_user_id": request.actor_user_id or None, "actor_email": request.actor_email or None}

def _to_incident_response(incident):
    return incident_pb2.IncidentResponse(
        id=incident.id,
        title=incident.title,
        description=incident.description,
        status=incident.status,
        severity=incident.severity,
        ci_id=incident.ci_id,
        ai_summary=incident.ai_summary or "",
        ai_summary_status=incident.ai_summary_status,
        ai_suggested_severity=incident.ai_suggested_severity or "",
        ai_suggested_status=incident.ai_suggested_status or "",
        created_at=_to_iso(incident.created_at),
        updated_at=_to_iso(incident.updated_at),
        assignee_user_id=incident.assignee_user_id or 0,
        sla_response_deadline=_to_iso(incident.sla["response_deadline"]),
        sla_resolution_deadline=_to_iso(incident.sla["resolution_deadline"]),
        sla_first_response_at=_to_iso(incident.first_response_at),
        sla_resolved_at=_to_iso(incident.resolved_at),
        sla_response_breached=incident.sla["response_breached"],
        sla_resolution_breached=incident.sla["resolution_breached"],
        sla_state=incident.sla["state"],
        sla_remaining_seconds=incident.sla["remaining_seconds"],
    )

class IncidentServiceServicer(incident_pb2_grpc.IncidentServiceServicer):
    def __init__(self, incident_service: IncidentService):
        self._incident_service = incident_service

    @track_grpc_metrics("Incident")
    async def CreateIncident(self, request, context):
        return await self._respond_with_incident(
            context,
            self._incident_service.create_incident(
                request.title, request.description, request.severity, request.ci_id, **_read_actor(request)
            ),
        )

    @track_grpc_metrics("Incident")
    async def GetIncident(self, request, context):
        return await self._respond_with_incident(context, self._incident_service.get_incident(request.id))

    @track_grpc_metrics("Incident")
    async def ListIncidents(self, request, context):
        page = await self._incident_service.list_incidents(
            status=request.status or None,
            severity=request.severity or None,
            assignee_user_id=request.assignee_user_id or None,
            unassigned_only=request.unassigned_only,
            ci_id=request.ci_id or None,
            search=request.search or None,
            created_after=_parse_iso(request.created_after),
            created_before=_parse_iso(request.created_before),
            sla_state=request.sla_state or None,
            sort_by=request.sort_by or None,
            sort_dir=request.sort_dir or None,
            page=request.page,
            page_size=request.page_size,
        )
        return incident_pb2.ListIncidentsResponse(
            incidents=[_to_incident_response(incident) for incident in page.incidents],
            total_count=page.total_count,
            page=page.page,
            page_size=page.page_size,
        )

    @track_grpc_metrics("Incident")
    async def GetIncidentWithCI(self, request, context):
        try:
            incident, ci = await self._incident_service.get_incident_with_ci(request.id)
        except INCIDENT_ERRORS as error:
            _set_error(context, error)
            return incident_pb2.IncidentWithCIResponse()

        response = incident_pb2.IncidentWithCIResponse(incident=_to_incident_response(incident))
        if ci:
            response.ci_name = ci.name
            response.ci_environment = ci.environment
            response.ci_type = ci.ci_type
            response.owner_name = ci.owner_name
            response.owner_email = ci.owner_email
        return response

    @track_grpc_metrics("Incident")
    async def AddIncidentUpdate(self, request, context):
        return await self._respond_with_incident(
            context, self._incident_service.add_update(request.incident_id, request.text, **_read_actor(request))
        )

    @track_grpc_metrics("Incident")
    async def GetIncidentUpdates(self, request, context):
        updates = await self._incident_service.list_updates(request.id)
        return incident_pb2.IncidentUpdateList(
            updates=[
                incident_pb2.IncidentUpdateResponse(
                    id=update.id,
                    incident_id=update.incident_id,
                    text=update.text,
                    author_user_id=update.author_user_id or 0,
                    created_at=_to_iso(update.created_at),
                )
                for update in updates
            ]
        )

    @track_grpc_metrics("Incident")
    async def AcceptSuggestedSeverity(self, request, context):
        return await self._respond_with_incident(
            context, self._incident_service.accept_suggested_severity(request.id, **_read_actor(request))
        )

    @track_grpc_metrics("Incident")
    async def AcceptSuggestedStatus(self, request, context):
        return await self._respond_with_incident(
            context, self._incident_service.accept_suggested_status(request.id, **_read_actor(request))
        )

    @track_grpc_metrics("Incident")
    async def UpdateIncident(self, request, context):
        return await self._respond_with_incident(
            context,
            self._incident_service.update_incident(
                request.id,
                request.title,
                request.description,
                request.severity,
                request.ci_id,
                **_read_actor(request),
            ),
        )

    @track_grpc_metrics("Incident")
    async def UpdateIncidentStatus(self, request, context):
        return await self._respond_with_incident(
            context, self._incident_service.update_status(request.id, request.status, **_read_actor(request))
        )

    @track_grpc_metrics("Incident")
    async def UpdateIncidentSeverity(self, request, context):
        return await self._respond_with_incident(
            context, self._incident_service.update_severity(request.id, request.severity, **_read_actor(request))
        )

    @track_grpc_metrics("Incident")
    async def AssignIncident(self, request, context):
        return await self._respond_with_incident(
            context,
            self._incident_service.assign_incident(
                request.id, request.assignee_user_id or None, **_read_actor(request)
            ),
        )

    @track_grpc_metrics("Incident")
    async def LinkChange(self, request, context):
        return await self._respond_with_empty(
            context,
            self._incident_service.link_change(request.incident_id, request.change_id, **_read_actor(request)),
        )

    @track_grpc_metrics("Incident")
    async def UnlinkChange(self, request, context):
        return await self._respond_with_empty(
            context,
            self._incident_service.unlink_change(request.incident_id, request.change_id, **_read_actor(request)),
        )

    @track_grpc_metrics("Incident")
    async def GetLinkedChangeIds(self, request, context):
        return incident_pb2.ChangeIdList(change_ids=await self._incident_service.list_change_ids(request.id))

    @track_grpc_metrics("Incident")
    async def GetIncidentIdsForChange(self, request, context):
        incident_ids = await self._incident_service.list_incident_ids_for_change(request.change_id)
        return incident_pb2.IncidentIdList(incident_ids=incident_ids)

    @track_grpc_metrics("Incident")
    async def DeleteIncident(self, request, context):
        return await self._respond_with_empty(
            context, self._incident_service.delete_incident(request.id, **_read_actor(request))
        )

    @staticmethod
    async def _respond_with_incident(context, call):
        try:
            return _to_incident_response(await call)
        except INCIDENT_ERRORS as error:
            _set_error(context, error)
            return incident_pb2.IncidentResponse()

    @staticmethod
    async def _respond_with_empty(context, call):
        try:
            await call
        except INCIDENT_ERRORS as error:
            _set_error(context, error)
        return incident_pb2.Empty()
