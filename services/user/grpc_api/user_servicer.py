import grpc

from shared.observability.grpc_metrics import track_grpc_metrics
from shared.protos import user_pb2, user_pb2_grpc
from services.user.bll.user_errors import (
    AdminRequired,
    EmailAlreadyRegistered,
    InvalidCredentials,
    InvalidRole,
    UserNotFound,
)
from services.user.bll.user_service import UserService

STATUS_CODES = {
    UserNotFound: grpc.StatusCode.NOT_FOUND,
    EmailAlreadyRegistered: grpc.StatusCode.ALREADY_EXISTS,
    InvalidCredentials: grpc.StatusCode.UNAUTHENTICATED,
    InvalidRole: grpc.StatusCode.INVALID_ARGUMENT,
    AdminRequired: grpc.StatusCode.PERMISSION_DENIED,
}
USER_ERRORS = tuple(STATUS_CODES)

def _set_error(context, error):
    context.set_code(STATUS_CODES[type(error)])
    context.set_details(str(error))

def _to_user_response(user):
    return user_pb2.UserResponse(id=user.id, name=user.name, email=user.email, role=user.role)

def _read_bearer_token(context) -> str:
    return dict(context.invocation_metadata()).get("authorization", "").removeprefix("Bearer ").strip()

class UserServiceServicer(user_pb2_grpc.UserServiceServicer):
    def __init__(self, user_service: UserService):
        self._user_service = user_service

    @track_grpc_metrics("user")
    async def GetAllUsers(self, request, context):
        users = await self._user_service.list_users()
        return user_pb2.UserList(users=[_to_user_response(user) for user in users])

    @track_grpc_metrics("user")
    async def GetUserById(self, request, context):
        try:
            return _to_user_response(await self._user_service.get_user(request.id))
        except USER_ERRORS as error:
            _set_error(context, error)
            return user_pb2.UserResponse()

    @track_grpc_metrics("user")
    async def CreateUser(self, request, context):
        try:
            user = await self._user_service.register_user(request.name, request.email, request.password)
            return _to_user_response(user)
        except USER_ERRORS as error:
            _set_error(context, error)
            return user_pb2.UserResponse()

    @track_grpc_metrics("user")
    async def Login(self, request, context):
        try:
            token = await self._user_service.log_in(request.email, request.password)
            return user_pb2.TokenResponse(access_token=token, token_type="bearer")
        except USER_ERRORS as error:
            _set_error(context, error)
            return user_pb2.TokenResponse()

    @track_grpc_metrics("user")
    async def UpdateUserRole(self, request, context):
        try:
            user = await self._user_service.change_role(request.id, request.role, _read_bearer_token(context))
            return _to_user_response(user)
        except USER_ERRORS as error:
            _set_error(context, error)
            return user_pb2.UserResponse()
