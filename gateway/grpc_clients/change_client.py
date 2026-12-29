import os
import grpc
from shared.protos import change_pb2
from shared.protos import change_pb2_grpc

CHANGE_SERVICE_ADDR = os.getenv("CHANGE_SERVICE_ADDR", "localhost:50054")

_stub = None

def _get_stub():
    global _stub
    if _stub is None:
        channel = grpc.aio.insecure_channel(CHANGE_SERVICE_ADDR)
        _stub = change_pb2_grpc.ChangeServiceStub(channel)
    return _stub

class ChangeServiceUnavailable(Exception):
    pass

class ChangeNotFound(Exception):
    pass

class InvalidChangeInput(Exception):
    pass

def _to_dict(change):
    return {
        "id": change.id,
        "title": change.title,
        "description": change.description,
        "status": change.status,
        "risk_level": change.risk_level,
        "ci_id": change.ci_id,
    }

async def list_changes():
    try:
        response = await _get_stub().ListChanges(change_pb2.Empty())
    except grpc.RpcError as e:
        print(f"gRPC-fel: {e.code()} {e.details()}")
        raise ChangeServiceUnavailable(str(e))
    return [_to_dict(c) for c in response.changes]

async def get_change(change_id: int):
    try:
        response = await _get_stub().GetChange(change_pb2.ChangeIdRequest(id=change_id))
    except grpc.RpcError as e:
        if e.code() == grpc.StatusCode.NOT_FOUND:
            raise ChangeNotFound(str(e))
        print(f"gRPC-fel: {e.code()} {e.details()}")
        raise ChangeServiceUnavailable(str(e))
    return _to_dict(response)

async def create_change(title: str, description: str, risk_level: str, ci_id: int, actor_user_id: int | None = None, actor_email: str | None = None):
    try:
        response = await _get_stub().CreateChange(change_pb2.CreateChangeRequest(
            title=title, description=description, risk_level=risk_level, ci_id=ci_id,
            actor_user_id=actor_user_id or 0, actor_email=actor_email or "",
        ))
    except grpc.RpcError as e:
        print(f"gRPC-fel: {e.code()} {e.details()}")
        raise ChangeServiceUnavailable(str(e))
    return _to_dict(response)

async def approve_change(change_id: int, actor_user_id: int | None = None, actor_email: str | None = None):
    try:
        response = await _get_stub().ApproveChange(change_pb2.ChangeActionRequest(
            id=change_id, actor_user_id=actor_user_id or 0, actor_email=actor_email or "",
        ))
    except grpc.RpcError as e:
        if e.code() == grpc.StatusCode.NOT_FOUND:
            raise ChangeNotFound(str(e))
        if e.code() == grpc.StatusCode.FAILED_PRECONDITION:
            raise InvalidChangeInput(e.details())
        print(f"gRPC-fel: {e.code()} {e.details()}")
        raise ChangeServiceUnavailable(str(e))
    return _to_dict(response)
