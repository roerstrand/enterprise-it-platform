from fastapi import APIRouter, Depends, HTTPException

from gateway.auth.dependencies import CurrentUser, admin_only, get_current_user, oauth2_schema
from gateway.grpc_clients.user_client import (
    EmailAlreadyExists,
    InvalidRole,
    RoleNotFound,
    RoleUpdateForbidden,
    UserServiceUnavailable,
    create_user,
    list_users,
    update_user_role,
)
from gateway.schemas.user_create import UserCreateSchema
from gateway.schemas.user_role_update import UserRoleUpdateSchema

router = APIRouter(prefix="/demo/api")

@router.get("/users")
async def api_list_users(user: CurrentUser = Depends(get_current_user)):
    # Alla inloggade behöver kunna slå upp namn (t.ex. författare i en incident-tidslinje),
    # men bara Admin får se hela katalogen med email+roll - annars läcker varje användares
    # email till t.ex. en Viewer bara för att de öppnar en annan sidas nätverksflik.
    try:
        users = await list_users()
    except UserServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")
    if user.role == "admin":
        return users
    return [{"id": u["id"], "name": u["name"]} for u in users]

@router.post("/users")
async def api_create_user(user: UserCreateSchema):
    # Öppen självregistrering - alltid roll "viewer" (se UserService.register_user), ingen auth krävs.
    try:
        return await create_user(user.name, user.email, user.password)
    except EmailAlreadyExists:
        raise HTTPException(status_code=409, detail="Email is already registered")
    except UserServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")

@router.put("/users/{user_id}/role")
async def api_update_user_role(user_id: int, body: UserRoleUpdateSchema, admin: CurrentUser = Depends(admin_only), token: str = Depends(oauth2_schema)):
    try:
        return await update_user_role(user_id, body.role, token)
    except RoleNotFound:
        raise HTTPException(status_code=404, detail="User not found")
    except InvalidRole as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RoleUpdateForbidden:
        raise HTTPException(status_code=403, detail="A valid admin token is required to change roles")
    except UserServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC service is down")
