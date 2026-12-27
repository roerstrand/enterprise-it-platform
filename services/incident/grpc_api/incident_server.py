import asyncio

import grpc
from grpc_health.v1 import health, health_pb2, health_pb2_grpc
from prometheus_client import start_http_server

from shared.observability.tracing import setup_tracing
from shared.protos import incident_pb2_grpc
from services.incident.grpc_api.incident_service_factory import create_incident_service
from services.incident.grpc_api.incident_servicer import IncidentServiceServicer

async def serve():
    setup_tracing("incident")
    start_http_server(9103)
    server = grpc.aio.server()
    incident_servicer = IncidentServiceServicer(create_incident_service())
    incident_pb2_grpc.add_IncidentServiceServicer_to_server(incident_servicer, server)

    health_servicer = health.aio.HealthServicer()
    health_pb2_grpc.add_HealthServicer_to_server(health_servicer, server)
    await health_servicer.set("", health_pb2.HealthCheckResponse.SERVING)

    server.add_insecure_port("[::]:50053")
    await server.start()
    await server.wait_for_termination()

if __name__ == "__main__":
    asyncio.run(serve())
