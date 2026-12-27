import asyncio

import grpc
import pytest
from grpc_health.v1 import health, health_pb2, health_pb2_grpc
from opentelemetry import trace
from opentelemetry.instrumentation.grpc import (
    GrpcAioInstrumentorClient,
    GrpcAioInstrumentorServer,
    GrpcInstrumentorClient,
    GrpcInstrumentorServer,
)
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from shared.observability import tracing
from shared.protos import cmdb_pb2, cmdb_pb2_grpc


class EmptyCmdbService(cmdb_pb2_grpc.CmdbServiceServicer):
    async def ListCIs(self, request, context):
        return cmdb_pb2.CIList()


@pytest.fixture(scope="module")
def span_exporter():
    exporter = InMemorySpanExporter()
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setattr(tracing, "OTLPSpanExporter", lambda **options: exporter)
        tracing.setup_tracing("test")
    yield exporter
    for instrumentor in (
        GrpcAioInstrumentorClient,
        GrpcAioInstrumentorServer,
        GrpcInstrumentorClient,
        GrpcInstrumentorServer,
    ):
        if instrumentor().is_instrumented_by_opentelemetry:
            instrumentor().uninstrument()


async def call_server(call):
    server = grpc.aio.server()
    cmdb_pb2_grpc.add_CmdbServiceServicer_to_server(EmptyCmdbService(), server)
    health_pb2_grpc.add_HealthServicer_to_server(health.aio.HealthServicer(), server)
    port = server.add_insecure_port("127.0.0.1:0")
    await server.start()
    async with grpc.aio.insecure_channel(f"127.0.0.1:{port}") as channel:
        await call(channel)
    await server.stop(None)


def collect_spans(span_exporter, call):
    span_exporter.clear()
    asyncio.run(call_server(call))
    trace.get_tracer_provider().force_flush()
    return {(span.name, span.kind.name) for span in span_exporter.get_finished_spans()}


def test_setup_tracing_records_client_and_server_span_for_service_call(span_exporter):
    spans = collect_spans(
        span_exporter,
        lambda channel: cmdb_pb2_grpc.CmdbServiceStub(channel).ListCIs(cmdb_pb2.Empty()),
    )

    assert {kind for _, kind in spans} == {"CLIENT", "SERVER"}


def test_setup_tracing_ignores_health_checks_on_server(span_exporter):
    spans = collect_spans(
        span_exporter,
        lambda channel: health_pb2_grpc.HealthStub(channel).Check(health_pb2.HealthCheckRequest()),
    )

    assert "SERVER" not in {kind for _, kind in spans}
