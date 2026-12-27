import asyncio

import grpc
from grpc_health.v1 import health, health_pb2, health_pb2_grpc
from prometheus_client import start_http_server

from shared.database.database import get_db_context
from shared.observability.tracing import setup_tracing
from shared.protos import audit_pb2_grpc
from services.audit.bll.audit_service import AuditService
from services.audit.dal import audit_repository
from services.audit.grpc_api.audit_servicer import AuditServiceServicer

async def serve():
    setup_tracing("audit")
    start_http_server(9105)
    server = grpc.aio.server()
    audit_service = AuditService(get_db_context, audit_repository)
    audit_pb2_grpc.add_AuditServiceServicer_to_server(AuditServiceServicer(audit_service), server)

    health_servicer = health.aio.HealthServicer()
    health_pb2_grpc.add_HealthServicer_to_server(health_servicer, server)
    await health_servicer.set("", health_pb2.HealthCheckResponse.SERVING)

    server.add_insecure_port("[::]:50055")
    await server.start()
    await server.wait_for_termination()

if __name__ == "__main__":
    asyncio.run(serve())
