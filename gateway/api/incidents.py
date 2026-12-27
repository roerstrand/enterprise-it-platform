import asyncio

from fastapi import APIRouter, Depends, HTTPException, Query

from gateway.auth.dependencies import CurrentUser, get_current_user, manage
from gateway.grpc_clients.change_client import ChangeNotFound, ChangeServiceUnavailable, get_change
from gateway.grpc_clients.incident_client import (
    IncidentNotFound,
    IncidentServiceUnavailable,
    InvalidIncidentInput,
    accept_suggested_severity,
    accept_suggested_status,
    add_incident_update,
    assign_incident,
    create_incident,
    delete_incident,
    get_incident_updates,
    get_incident_with_ci,
    get_linked_change_ids,
    link_change,
    list_incidents,
    unlink_change,
    update_incident,
    update_incident_severity,
    update_incident_status,
)
from gateway.schemas.incident_assignee_update import IncidentAssigneeUpdateSchema
from gateway.schemas.incident_change_link import IncidentChangeLinkSchema
from gateway.schemas.incident_create import IncidentCreateSchema
from gateway.schemas.incident_edit import IncidentEditSchema
from gateway.schemas.incident_severity_update import IncidentSeverityUpdateSchema
from gateway.schemas.incident_status_update import IncidentStatusUpdateSchema
from gateway.schemas.incident_update_create import IncidentUpdateCreateSchema

router = APIRouter(prefix="/demo/api")

@router.get("/incidents")
async def api_list_incidents(
    status: str | None = Query(default=None),
    severity: str | None = Query(default=None),
    assignee_user_id: int | None = Query(default=None),
    unassigned_only: bool = Query(default=False),
    ci_id: int | None = Query(default=None),
    sla_state: str | None = Query(default=None),
    search: str | None = Query(default=None),
    created_after: str | None = Query(default=None),
    created_before: str | None = Query(default=None),
    sort_by: str = Query(default="created_at"),
    sort_dir: str = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    user: CurrentUser = Depends(get_current_user),
):
    try:
        return await list_incidents(
            status=status, severity=severity, assignee_user_id=assignee_user_id,
            unassigned_only=unassigned_only, ci_id=ci_id, sla_state=sla_state, search=search,
            created_after=created_after, created_before=created_before,
            sort_by=sort_by, sort_dir=sort_dir, page=page, page_size=page_size,
        )
    except IncidentServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")

@router.get("/incidents/{incident_id}")
async def api_get_incident(incident_id: int, user: CurrentUser = Depends(get_current_user)):
    try:
        return await get_incident_with_ci(incident_id)
    except IncidentNotFound:
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")
    except IncidentServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")

@router.post("/incidents")
async def api_create_incident(incident: IncidentCreateSchema, user: CurrentUser = Depends(manage)):
    try:
        return await create_incident(incident.title, incident.description, incident.severity, incident.ci_id, user.id, user.email)
    except InvalidIncidentInput as e:
        raise HTTPException(status_code=400, detail=str(e))
    except IncidentServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")

@router.post("/incidents/{incident_id}/updates")
async def api_add_incident_update(incident_id: int, update: IncidentUpdateCreateSchema, user: CurrentUser = Depends(manage)):
    try:
        return await add_incident_update(incident_id, update.text, user.id, user.email)
    except IncidentNotFound:
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")
    except IncidentServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")

@router.get("/incidents/{incident_id}/updates")
async def api_list_incident_updates(incident_id: int, user: CurrentUser = Depends(get_current_user)):
    try:
        return await get_incident_updates(incident_id)
    except IncidentServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")

@router.post("/incidents/{incident_id}/accept-severity")
async def api_accept_incident_severity(incident_id: int, user: CurrentUser = Depends(manage)):
    try:
        return await accept_suggested_severity(incident_id, user.id, user.email)
    except IncidentNotFound:
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")
    except InvalidIncidentInput as e:
        # Latent idag (AcceptSuggestedSeverity kastar aldrig detta ännu) men symmetrisk med
        # accept-status nedan - samma anropsform, samma audit-mönster, ska hanteras likadant.
        raise HTTPException(status_code=409, detail=str(e))
    except IncidentServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")

@router.post("/incidents/{incident_id}/accept-status")
async def api_accept_incident_status(incident_id: int, user: CurrentUser = Depends(manage)):
    try:
        return await accept_suggested_status(incident_id, user.id, user.email)
    except IncidentNotFound:
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")
    except InvalidIncidentInput as e:
        raise HTTPException(status_code=409, detail=str(e))
    except IncidentServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")

@router.put("/incidents/{incident_id}")
async def api_update_incident(incident_id: int, incident: IncidentEditSchema, user: CurrentUser = Depends(manage)):
    try:
        return await update_incident(incident_id, incident.title, incident.description, incident.severity, incident.ci_id, user.id, user.email)
    except IncidentNotFound:
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")
    except InvalidIncidentInput as e:
        raise HTTPException(status_code=400, detail=str(e))
    except IncidentServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")

@router.put("/incidents/{incident_id}/status")
async def api_update_incident_status(incident_id: int, body: IncidentStatusUpdateSchema, user: CurrentUser = Depends(manage)):
    try:
        return await update_incident_status(incident_id, body.status, user.id, user.email)
    except IncidentNotFound:
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")
    except InvalidIncidentInput as e:
        # Ogiltig lifecycle-övergång (t.ex. open -> resolved) - 409 Conflict, inte 400
        raise HTTPException(status_code=409, detail=str(e))
    except IncidentServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")

@router.put("/incidents/{incident_id}/severity")
async def api_update_incident_severity(incident_id: int, body: IncidentSeverityUpdateSchema, user: CurrentUser = Depends(manage)):
    try:
        return await update_incident_severity(incident_id, body.severity, user.id, user.email)
    except IncidentNotFound:
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")
    except InvalidIncidentInput as e:
        raise HTTPException(status_code=400, detail=str(e))
    except IncidentServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")

@router.put("/incidents/{incident_id}/assignee")
async def api_assign_incident(incident_id: int, body: IncidentAssigneeUpdateSchema, user: CurrentUser = Depends(manage)):
    try:
        return await assign_incident(incident_id, body.assignee_user_id, user.id, user.email)
    except IncidentNotFound:
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")
    except InvalidIncidentInput as e:
        # "User X not found" (ogiltigt assignee_user_id) - 400, inte 409, det är inputvalidering
        raise HTTPException(status_code=400, detail=str(e))
    except IncidentServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")

@router.get("/incidents/{incident_id}/changes")
async def api_get_linked_changes(incident_id: int, user: CurrentUser = Depends(get_current_user)):
    try:
        change_ids = await get_linked_change_ids(incident_id)
        changes = await asyncio.gather(*(get_change(cid) for cid in change_ids), return_exceptions=True)
    except IncidentServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")
    # En länkad change kan i teorin ha försvunnit ur ChangeService - hoppa över den posten istället
    # för att låta hela listan misslyckas
    return [c for c in changes if not isinstance(c, Exception)]

@router.post("/incidents/{incident_id}/changes")
async def api_link_change(incident_id: int, body: IncidentChangeLinkSchema, user: CurrentUser = Depends(manage)):
    try:
        await get_change(body.change_id)
    except ChangeNotFound:
        raise HTTPException(status_code=404, detail=f"Change {body.change_id} not found")
    except ChangeServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")
    try:
        await link_change(incident_id, body.change_id, user.id, user.email)
        return {"linked": body.change_id}
    except IncidentNotFound:
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")
    except IncidentServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")

@router.delete("/incidents/{incident_id}/changes/{change_id}")
async def api_unlink_change(incident_id: int, change_id: int, user: CurrentUser = Depends(manage)):
    try:
        await unlink_change(incident_id, change_id, user.id, user.email)
        return {"unlinked": change_id}
    except IncidentServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")

@router.delete("/incidents/{incident_id}")
async def api_delete_incident(incident_id: int, user: CurrentUser = Depends(manage)):
    try:
        await delete_incident(incident_id, user.id, user.email)
        return {"deleted": incident_id}
    except IncidentNotFound:
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")
    except IncidentServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")
