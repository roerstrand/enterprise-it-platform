using System.Text.Json;
using AuditService.Grpc;
using ChangeService.Dtos;
using Grpc.Net.Client;

namespace ChangeService.Services;

public sealed class AuditServiceEventRecorder : IAuditEventRecorder
{
    private readonly string _auditServiceAddress;
    private readonly ILogger<AuditServiceEventRecorder> _logger;

    public AuditServiceEventRecorder(IConfiguration configuration, ILogger<AuditServiceEventRecorder> logger)
    {
        _auditServiceAddress = configuration["AUDIT_SERVICE_ADDR"] ?? "localhost:50055";
        _logger = logger;
    }

    public async Task RecordChangeEventAsync(ChangeAuditEvent changeAuditEvent)
    {
        try
        {
            using var channel = GrpcChannel.ForAddress($"http://{_auditServiceAddress}");
            var auditServiceClient = new AuditService.Grpc.AuditService.AuditServiceClient(channel);
            await auditServiceClient.RecordAuditEventAsync(new RecordAuditEventRequest
            {
                ActorUserId = changeAuditEvent.ActorUserId,
                ActorEmail = changeAuditEvent.ActorEmail,
                Action = changeAuditEvent.Action,
                EntityType = "change",
                EntityId = changeAuditEvent.ChangeId.ToString(),
                BeforeJson = SerializeOrEmpty(changeAuditEvent.Before),
                AfterJson = SerializeOrEmpty(changeAuditEvent.After)
            });
        }
        catch (Exception exception)
        {
            _logger.LogError(
                exception,
                "Failed to record audit event {Action} for change {ChangeId} at {AuditServiceAddress}",
                changeAuditEvent.Action,
                changeAuditEvent.ChangeId,
                _auditServiceAddress);
        }
    }

    private static string SerializeOrEmpty(object? value) =>
        value is null ? "" : JsonSerializer.Serialize(value);
}
