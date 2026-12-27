using ChangeService.Bll.Dtos;

namespace ChangeService.Bll;

public interface IAuditEventRecorder
{
    Task RecordChangeEventAsync(ChangeAuditEvent changeAuditEvent);
}
