using ChangeService.Bll;
using ChangeService.Bll.Dtos;

namespace ChangeService.Tests;

public sealed class InMemoryAuditEventRecorder : IAuditEventRecorder
{
    public List<ChangeAuditEvent> RecordedEvents { get; } = [];

    public Task RecordChangeEventAsync(ChangeAuditEvent changeAuditEvent)
    {
        RecordedEvents.Add(changeAuditEvent);
        return Task.CompletedTask;
    }
}
