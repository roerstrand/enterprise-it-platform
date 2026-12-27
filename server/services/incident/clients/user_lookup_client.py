import os

import grpc

from shared.protos import user_pb2, user_pb2_grpc
from services.incident.bll.incident_errors import AssigneeLookupUnavailable, AssigneeNotFound

USER_SERVICE_ADDR = os.getenv("USER_SERVICE_ADDR", "localhost:50051")

async def get_user_name(user_id: int) -> str:
    try:
        async with grpc.aio.insecure_channel(USER_SERVICE_ADDR) as channel:
            user = await user_pb2_grpc.UserServiceStub(channel).GetUserById(user_pb2.UserIdRequest(id=user_id))
    except grpc.RpcError as error:
        if error.code() == grpc.StatusCode.NOT_FOUND:
            raise AssigneeNotFound(user_id)
        raise AssigneeLookupUnavailable()
    return user.name
