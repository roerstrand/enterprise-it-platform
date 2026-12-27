namespace ChangeService.Bll.Dtos;

public sealed record ChangeAuditEvent(
    int ActorUserId,
    string ActorEmail,
    string Action,
    int ChangeId,
    object? Before,
    object? After);
