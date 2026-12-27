using ChangeService.Bll.Dtos;
using ChangeService.Grpc.Clients;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging.Abstractions;

namespace ChangeService.Tests;

public sealed class AuditServiceEventRecorderTests
{
    [Fact]
    public async Task RecordChangeEventAsync_WhenAuditServiceIsUnreachable_DoesNotThrow()
    {
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(new Dictionary<string, string?> { ["AUDIT_SERVICE_ADDR"] = "localhost:1" })
            .Build();
        var auditEventRecorder = new AuditServiceEventRecorder(
            configuration, NullLogger<AuditServiceEventRecorder>.Instance);
        var changeAuditEvent = new ChangeAuditEvent(1, "admin@test.com", "change.created", 1, null, null);

        var exception = await Record.ExceptionAsync(
            () => auditEventRecorder.RecordChangeEventAsync(changeAuditEvent));

        Assert.Null(exception);
    }
}
