import grpc

from shared.observability.grpc_metrics import track_grpc_metrics
from shared.protos import cmdb_pb2, cmdb_pb2_grpc
from services.cmdb.bll.cmdb_errors import ConfigurationItemNotFound
from services.cmdb.bll.cmdb_service import CmdbService

def _set_not_found(context, error: ConfigurationItemNotFound):
    context.set_code(grpc.StatusCode.NOT_FOUND)
    context.set_details(str(error))

def _to_ci_response(ci):
    return cmdb_pb2.CIResponse(
        id=ci.id,
        name=ci.name,
        ci_type=ci.ci_type,
        environment=ci.environment,
        owner_team_id=ci.owner_team_id,
        owner_user_id=ci.owner_user_id,
    )

def _read_actor(request) -> dict:
    return {"actor_user_id": request.actor_user_id or None, "actor_email": request.actor_email or None}

class CmdbServiceServicer(cmdb_pb2_grpc.CmdbServiceServicer):
    def __init__(self, cmdb_service: CmdbService):
        self._cmdb_service = cmdb_service

    @track_grpc_metrics("cmdb")
    async def CreateCI(self, request, context):
        ci = await self._cmdb_service.create_ci(
            request.name,
            request.ci_type,
            request.environment,
            request.owner_team_id if request.HasField("owner_team_id") else None,
            request.owner_user_id if request.HasField("owner_user_id") else None,
            **_read_actor(request),
        )
        return _to_ci_response(ci)

    @track_grpc_metrics("cmdb")
    async def GetCI(self, request, context):
        try:
            return _to_ci_response(await self._cmdb_service.get_ci(request.id))
        except ConfigurationItemNotFound as error:
            _set_not_found(context, error)
            return cmdb_pb2.CIResponse()

    @track_grpc_metrics("cmdb")
    async def ListCIs(self, request, context):
        return cmdb_pb2.CIList(cis=[_to_ci_response(ci) for ci in await self._cmdb_service.list_cis()])

    @track_grpc_metrics("cmdb")
    async def CreateRelationship(self, request, context):
        relationship = await self._cmdb_service.create_relationship(
            request.source_ci_id, request.target_ci_id, request.relationship_type
        )
        return cmdb_pb2.RelationshipResponse(
            id=relationship.id,
            source_ci_id=relationship.source_ci_id,
            target_ci_id=relationship.target_ci_id,
            relationship_type=relationship.relationship_type,
        )

    @track_grpc_metrics("cmdb")
    async def GetRelatedCIs(self, request, context):
        cis = await self._cmdb_service.get_related_cis(request.id)
        return cmdb_pb2.CIList(cis=[_to_ci_response(ci) for ci in cis])

    @track_grpc_metrics("cmdb")
    async def GetCIWithOwner(self, request, context):
        try:
            ci_with_owner = await self._cmdb_service.get_ci_with_owner(request.id)
        except ConfigurationItemNotFound as error:
            _set_not_found(context, error)
            return cmdb_pb2.CIWithOwnerResponse()
        return cmdb_pb2.CIWithOwnerResponse(
            ci=_to_ci_response(ci_with_owner.ci),
            owner_name=ci_with_owner.owner_name,
            owner_email=ci_with_owner.owner_email,
        )

    @track_grpc_metrics("cmdb")
    async def UpdateCI(self, request, context):
        try:
            ci = await self._cmdb_service.update_ci(
                request.id, request.name, request.ci_type, request.environment, **_read_actor(request)
            )
            return _to_ci_response(ci)
        except ConfigurationItemNotFound as error:
            _set_not_found(context, error)
            return cmdb_pb2.CIResponse()

    @track_grpc_metrics("cmdb")
    async def DeleteCI(self, request, context):
        try:
            await self._cmdb_service.delete_ci(request.id, **_read_actor(request))
        except ConfigurationItemNotFound as error:
            _set_not_found(context, error)
        return cmdb_pb2.Empty()
