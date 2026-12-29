import asyncio

import grpc
from grpc_health.v1 import health, health_pb2, health_pb2_grpc
from prometheus_client import start_http_server

from shared.database.database import get_db_context
from shared.clients.audit_event_recorder import record_audit_event
from shared.observability.tracing import setup_tracing
from shared.protos import cmdb_pb2_grpc
from services.cmdb.bll.cmdb_service import CmdbService
from services.cmdb.caching import cache
from services.cmdb.clients.user_lookup_client import get_user_by_id
from services.cmdb.dal import cmdb_repository
from services.cmdb.grpc_api.cmdb_servicer import CmdbServiceServicer
from services.cmdb.messaging.publisher import publish_event

async def serve():
    setup_tracing("cmdb")
    start_http_server(9102)
    server = grpc.aio.server()
    cmdb_service = CmdbService(
        get_db_context, cmdb_repository, cache, publish_event, get_user_by_id, record_audit_event
    )
    cmdb_pb2_grpc.add_CmdbServiceServicer_to_server(CmdbServiceServicer(cmdb_service), server)

    health_servicer = health.aio.HealthServicer()
    health_pb2_grpc.add_HealthServicer_to_server(health_servicer, server)
    await health_servicer.set("", health_pb2.HealthCheckResponse.SERVING)

    server.add_insecure_port("[::]:50052")
    await server.start()
    await server.wait_for_termination()

if __name__ == "__main__":
    asyncio.run(serve())
