import os

import grpc

from shared.protos import user_pb2, user_pb2_grpc

USER_SERVICE_ADDR = os.getenv("USER_SERVICE_ADDR", "localhost:50051")

async def get_user_by_id(user_id: int):
    async with grpc.aio.insecure_channel(USER_SERVICE_ADDR) as channel:
        return await user_pb2_grpc.UserServiceStub(channel).GetUserById(user_pb2.UserIdRequest(id=user_id))
