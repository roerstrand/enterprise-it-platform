using ChangeService.Bll;
using ChangeService.Bll.Dtos;
using ChangeService.Bll.Results;

namespace ChangeService.Tests;

public sealed class ChangeManagementServiceTests
{
    private static readonly ActorDto Admin = new(2, "admin@test.com");

    private readonly InMemoryChangeRepository _changeRepository = new();
    private readonly InMemoryAuditEventRecorder _auditEventRecorder = new();
    private readonly ChangeManagementService _changeManagementService;

    public ChangeManagementServiceTests() =>
        _changeManagementService = new ChangeManagementService(
            _changeRepository, _auditEventRecorder, new StubConfigurationItemReader());

    [Fact]
    public async Task CreateChangeAsync_StartsAsRequested()
    {
        var created = await CreateChangeAsync();

        Assert.Equal("requested", created.Status);
    }

    [Fact]
    public async Task ApproveChangeAsync_WhenRequested_ReturnsApprovedChange()
    {
        var created = await CreateChangeAsync();

        var result = await _changeManagementService.ApproveChangeAsync(created.Id, Admin);

        Assert.Equal(ChangeResultStatus.Ok, result.Status);
        Assert.Equal("approved", result.Change!.Status);
    }

    [Fact]
    public async Task ApproveChangeAsync_WhenAlreadyApproved_SavesNothing()
    {
        var created = await CreateChangeAsync();
        await _changeManagementService.ApproveChangeAsync(created.Id, Admin);
        var saveCount = _changeRepository.SaveCount;

        var result = await _changeManagementService.ApproveChangeAsync(created.Id, Admin);

        Assert.Equal(ChangeResultStatus.AlreadyApproved, result.Status);
        Assert.Equal(saveCount, _changeRepository.SaveCount);
    }

    [Fact]
    public async Task ApproveChangeAsync_WithUnknownId_ReturnsNotFound()
    {
        var result = await _changeManagementService.ApproveChangeAsync(99, Admin);

        Assert.Equal(ChangeResultStatus.NotFound, result.Status);
    }

    private Task<ChangeDto> CreateChangeAsync() =>
        _changeManagementService.CreateChangeAsync(
            new NewChangeDto("Resize database", "Planned maintenance", "low", 12), Admin);
}
