import asyncio

from fastapi import APIRouter, Depends, HTTPException

from gateway.auth.dependencies import CurrentUser, get_current_user, manage
from gateway.grpc_clients.change_client import (
    ChangeNotFound,
    ChangeServiceUnavailable,
    InvalidChangeInput,
    approve_change,
    create_change,
    get_change,
    list_changes,
)
from gateway.grpc_clients.incident_client import (
    IncidentServiceUnavailable,
    get_incident,
    get_incident_ids_for_change,
)
from gateway.schemas.change_create import ChangeCreateSchema

router = APIRouter(prefix="/demo/api")

@router.get("/changes")
async def api_list_changes(user: CurrentUser = Depends(get_current_user)):
    try:
        return await list_changes()
    except ChangeServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")

@router.get("/changes/{change_id}")
async def api_get_change(change_id: int, user: CurrentUser = Depends(get_current_user)):
    try:
        change = await get_change(change_id)
        incident_ids = await get_incident_ids_for_change(change_id)
        incidents = await asyncio.gather(*(get_incident(iid) for iid in incident_ids), return_exceptions=True)
    except ChangeNotFound:
        raise HTTPException(status_code=404, detail=f"Change {change_id} not found")
    except (ChangeServiceUnavailable, IncidentServiceUnavailable):
        raise HTTPException(status_code=503, detail="gRPC service is down")
    return {
        **change,
        "related_incidents": [i for i in incidents if not isinstance(i, Exception)],
    }

@router.post("/changes")
async def api_create_change(change: ChangeCreateSchema, user: CurrentUser = Depends(manage)):
    try:
        return await create_change(change.title, change.description, change.risk_level, change.ci_id, user.id, user.email)
    except ChangeServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")

@router.post("/changes/{change_id}/approve")
async def api_approve_change(change_id: int, user: CurrentUser = Depends(manage)):
    try:
        return await approve_change(change_id, user.id, user.email)
    except ChangeNotFound:
        raise HTTPException(status_code=404, detail=f"Change {change_id} not found")
    except InvalidChangeInput as e:
        raise HTTPException(status_code=409, detail=str(e))
    except ChangeServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")
