using ChangeService.Bll.Dtos;
using ChangeService.Bll.Results;
using ChangeService.Dal;
using ChangeService.Dal.Models;

namespace ChangeService.Bll;

public sealed class ChangeManagementService : IChangeManagementService
{
    private const string ApprovedStatus = "approved";

    private readonly IChangeRepository _changeRepository;
    private readonly IAuditEventRecorder _auditEventRecorder;
    private readonly IConfigurationItemReader _configurationItemReader;

    public ChangeManagementService(
        IChangeRepository changeRepository,
        IAuditEventRecorder auditEventRecorder,
        IConfigurationItemReader configurationItemReader)
    {
        _changeRepository = changeRepository;
        _auditEventRecorder = auditEventRecorder;
        _configurationItemReader = configurationItemReader;
    }

    public async Task<ChangeDto> CreateChangeAsync(NewChangeDto newChange, ActorDto actor)
    {
        var change = new Change
        {
            Title = newChange.Title,
            Description = newChange.Description,
            RiskLevel = newChange.RiskLevel,
            CiId = newChange.ConfigurationItemId
        };
        await _changeRepository.AddAsync(change);

        await _auditEventRecorder.RecordChangeEventAsync(new ChangeAuditEvent(
            actor.UserId, actor.Email, "change.created", change.Id,
            Before: null,
            After: new { title = change.Title, riskLevel = change.RiskLevel, ciId = change.CiId, status = change.Status }));

        return ToDto(change);
    }

    public async Task<ChangeDto?> FindChangeAsync(int changeId)
    {
        var change = await _changeRepository.FindAsync(changeId);
        return change is null ? null : ToDto(change);
    }

    public async Task<ChangeWithConfigurationItemDto?> FindChangeWithConfigurationItemAsync(int changeId)
    {
        var change = await FindChangeAsync(changeId);
        if (change is null) return null;

        var configurationItem = await _configurationItemReader.GetWithOwnerAsync(change.ConfigurationItemId);
        return new ChangeWithConfigurationItemDto(change, configurationItem);
    }

    public async Task<IReadOnlyList<ChangeDto>> ListChangesAsync() =>
        (await _changeRepository.ListAsync()).Select(ToDto).ToList();

    public async Task<ChangeResult> ApproveChangeAsync(int changeId, ActorDto actor)
    {
        var change = await _changeRepository.FindAsync(changeId);
        if (change is null) return new ChangeResult(ChangeResultStatus.NotFound);
        if (change.Status == ApprovedStatus) return new ChangeResult(ChangeResultStatus.AlreadyApproved, ToDto(change));

        var previousStatus = change.Status;
        change.Status = ApprovedStatus;
        await _changeRepository.SaveAsync();

        await _auditEventRecorder.RecordChangeEventAsync(new ChangeAuditEvent(
            actor.UserId, actor.Email, "change.approved", change.Id,
            Before: new { status = previousStatus },
            After: new { status = change.Status }));

        return new ChangeResult(ChangeResultStatus.Ok, ToDto(change));
    }

    private static ChangeDto ToDto(Change change) =>
        new(change.Id, change.Title, change.Description, change.Status, change.RiskLevel, change.CiId);
}
