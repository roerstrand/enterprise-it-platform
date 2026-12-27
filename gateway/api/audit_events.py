from fastapi import APIRouter, Depends, HTTPException, Query

from gateway.auth.dependencies import CurrentUser, admin_only
from gateway.grpc_clients.audit_client import AuditServiceUnavailable, list_audit_events

router = APIRouter(prefix="/demo/api")

@router.get("/audit")
async def api_list_audit_events(
    entity_type: str | None = Query(default=None),
    entity_id: str | None = Query(default=None),
    action: str | None = Query(default=None),
    limit: int = Query(default=200, le=500),
    admin: CurrentUser = Depends(admin_only),
):
    try:
        return await list_audit_events(entity_type, entity_id, action, limit)
    except AuditServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")
