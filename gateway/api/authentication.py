from fastapi import APIRouter, Depends, HTTPException

from gateway.auth.dependencies import CurrentUser, get_current_user
from gateway.grpc_clients.user_client import InvalidCredentials, UserServiceUnavailable, login
from gateway.schemas.user_login import UserLoginSchema

router = APIRouter(prefix="/demo/api")

@router.post("/login")
async def api_login(credentials: UserLoginSchema):
    try:
        return await login(credentials.email, credentials.password)
    except InvalidCredentials:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    except UserServiceUnavailable:
        raise HTTPException(status_code=503, detail="gRPC services is down")

@router.get("/me")
def api_me(user: CurrentUser = Depends(get_current_user)):
    return user.to_dict()
