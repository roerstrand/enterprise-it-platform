import os

import grpc

from shared.protos import cmdb_pb2, cmdb_pb2_grpc
from services.incident.bll.dtos.incident_dtos import AffectedCiDto

CMDB_SERVICE_ADDR = os.getenv("CMDB_SERVICE_ADDR", "localhost:50052")

async def get_affected_ci(ci_id: int) -> AffectedCiDto | None:
    try:
        async with grpc.aio.insecure_channel(CMDB_SERVICE_ADDR) as channel:
            response = await cmdb_pb2_grpc.CmdbServiceStub(channel).GetCIWithOwner(cmdb_pb2.CIIdRequest(id=ci_id))
    except grpc.RpcError as error:
        print(f"[incident_service] CMDB lookup failed for ci_id={ci_id}: {error}")
        return None
    return AffectedCiDto(
        response.ci.name, response.ci.environment, response.ci.ci_type, response.owner_name, response.owner_email
    )
