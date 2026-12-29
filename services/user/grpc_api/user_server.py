import asyncio

import grpc
from grpc_health.v1 import health, health_pb2, health_pb2_grpc
from prometheus_client import start_http_server

from shared.database.database import get_db_context
from shared.observability.tracing import setup_tracing
from shared.protos import user_pb2_grpc
from services.user.bll.user_service import UserService
from services.user.dal import user_repository
from services.user.grpc_api.user_servicer import UserServiceServicer

async def serve():
    setup_tracing("user")
    start_http_server(9101)
    server = grpc.aio.server()
    user_service = UserService(get_db_context, user_repository)
    user_pb2_grpc.add_UserServiceServicer_to_server(UserServiceServicer(user_service), server)

    health_servicer = health.aio.HealthServicer()
    health_pb2_grpc.add_HealthServicer_to_server(health_servicer, server)
    await health_servicer.set("", health_pb2.HealthCheckResponse.SERVING)

    server.add_insecure_port("[::]:50051")
    await server.start()
    await server.wait_for_termination()

if __name__ == "__main__":
    asyncio.run(serve())
