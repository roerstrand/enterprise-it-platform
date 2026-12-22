using ChangeService.Dtos;

namespace ChangeService.Services;

public interface IAuditEventRecorder
{
    Task RecordChangeEventAsync(ChangeAuditEvent changeAuditEvent);
}
