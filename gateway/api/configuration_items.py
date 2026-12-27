import asyncio

from fastapi import APIRouter, Depends, HTTPException

from gateway.auth.dependencies import CurrentUser, get_current_user, manage
from gateway.grpc_clients.audit_client import AuditServiceUnavailable, list_audit_events
from gateway.grpc_clients.change_client import ChangeServiceUnavailable, list_changes
from gateway.grpc_clients.cmdb_client import (
    CINotFound,
    CmdbServiceUnavailable,
    create_ci,
    delete_ci,
    get_ci_with_owner,
    get_related_cis,
    list_cis,
    update_ci,
)
from gateway.grpc_clients.incident_client import IncidentServiceUnavailable, list_incidents
from gateway.schemas.ci_create import CICreateSchema
from gateway.schemas.ci_edit import CIEditSchema

router = APIRouter(prefix="/demo/api")

@router.get("/cis")
async def api_list_cis(user: CurrentUser = Depends(get_current_user)):
    try:
        return await list_cis()
    except CmdbServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")

@router.get("/cis/{ci_id}")
async def api_get_ci(ci_id: int, user: CurrentUser = Depends(get_current_user)):
    # Aggregerar CMDB (ägare, relaterade CI:n) + Incident + Change + Audit i gatewayen istället för
    # att duplicera data mellan tjänster - varje tjänst förblir källan till sin egen domän, precis
    # som GetIncidentWithCI redan gör i motsatt riktning (incident -> CI-info).
    try:
        ci_task = get_ci_with_owner(ci_id)
        related_task = get_related_cis(ci_id)
        incidents_task = list_incidents(ci_id=ci_id, page_size=100, sort_by="created_at", sort_dir="desc")
        changes_task = list_changes()
        audit_task = list_audit_events(entity_type="ci", entity_id=str(ci_id), limit=50)

        ci, related, incidents_result, all_changes, audit_events = await asyncio.gather(
            ci_task, related_task, incidents_task, changes_task, audit_task
        )
    except CINotFound:
        raise HTTPException(status_code=404, detail=f"CI {ci_id} not found")
    except (CmdbServiceUnavailable, IncidentServiceUnavailable, ChangeServiceUnavailable, AuditServiceUnavailable):
        raise HTTPException(status_code=503, detail="gRPC service is down")

    incidents = incidents_result["incidents"]
    changes = [c for c in all_changes if c["ci_id"] == ci_id]

    return {
        **ci,
        "related_cis": related,
        "incidents": incidents,
        "active_incidents": [i for i in incidents if i["status"] not in ("resolved", "closed")],
        "changes": changes,
        "audit_events": audit_events,
    }

@router.post("/cis")
async def api_create_ci(ci: CICreateSchema, user: CurrentUser = Depends(manage)):
    try:
        return await create_ci(ci.name, ci.ci_type, ci.environment, user.id, user.id, user.email)
    except CmdbServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")

@router.put("/cis/{ci_id}")
async def api_update_ci(ci_id: int, ci: CIEditSchema, user: CurrentUser = Depends(manage)):
    try:
        return await update_ci(ci_id, ci.name, ci.ci_type, ci.environment, user.id, user.email)
    except CmdbServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")

@router.delete("/cis/{ci_id}")
async def api_delete_ci(ci_id: int, user: CurrentUser = Depends(manage)):
    try:
        await delete_ci(ci_id, user.id, user.email)
        return {"deleted": ci_id}
    except CmdbServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")
