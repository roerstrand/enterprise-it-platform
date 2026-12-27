using ChangeService.Bll;
using ChangeService.Dal;
using ChangeService.Grpc;
using Grpc.Core;

namespace ChangeService.Tests;

public sealed class ChangeGrpcServiceTests : IClassFixture<PostgresDatabaseFixture>, IAsyncDisposable
{
    private const int UnknownChangeId = 999_999;
    private static readonly ServerCallContext UnusedCallContext = null!;

    private readonly PostgresDatabaseFixture _postgresDatabaseFixture;
    private readonly ChangeDbContext _changeDbContext;
    private readonly InMemoryAuditEventRecorder _auditEventRecorder = new();
    private readonly ChangeGrpcService _changeService;

    public ChangeGrpcServiceTests(PostgresDatabaseFixture postgresDatabaseFixture)
    {
        _postgresDatabaseFixture = postgresDatabaseFixture;
        _changeDbContext = postgresDatabaseFixture.CreateChangeDbContext();
        _changeService = new ChangeGrpcService(new ChangeManagementService(
            new ChangeRepository(_changeDbContext), _auditEventRecorder, new StubConfigurationItemReader()));
    }

    public ValueTask DisposeAsync() => _changeDbContext.DisposeAsync();

    [Fact]
    public async Task CreateChange_WithValidRequest_SavesChangeAsRequested()
    {
        var created = await CreateChangeAsync("Upgrade PostgreSQL");

        await using var separateDbContext = _postgresDatabaseFixture.CreateChangeDbContext();
        var saved = await separateDbContext.Changes.FindAsync([created.Id], TestContext.Current.CancellationToken);

        Assert.NotNull(saved);
        Assert.Equal("Upgrade PostgreSQL", saved.Title);
        Assert.Equal("Planned maintenance", saved.Description);
        Assert.Equal("medium", saved.RiskLevel);
        Assert.Equal(12, saved.CiId);
        Assert.Equal("requested", saved.Status);
    }

    [Fact]
    public async Task CreateChange_WithValidRequest_RecordsCreatedEventWithActor()
    {
        var created = await CreateChangeAsync("Replace load balancer");

        var recorded = Assert.Single(_auditEventRecorder.RecordedEvents);
        Assert.Equal("change.created", recorded.Action);
        Assert.Equal(created.Id, recorded.ChangeId);
        Assert.Equal(1, recorded.ActorUserId);
        Assert.Equal("operator@test.com", recorded.ActorEmail);
        Assert.Null(recorded.Before);
    }

    [Fact]
    public async Task GetChange_WithExistingId_ReturnsChange()
    {
        var created = await CreateChangeAsync("Rotate certificates");

        var found = await _changeService.GetChange(new ChangeIdRequest { Id = created.Id }, UnusedCallContext);

        Assert.Equal(created, found);
    }

    [Fact]
    public async Task GetChange_WithUnknownId_ThrowsNotFound()
    {
        var exception = await Assert.ThrowsAsync<RpcException>(
            () => _changeService.GetChange(new ChangeIdRequest { Id = UnknownChangeId }, UnusedCallContext));

        Assert.Equal(StatusCode.NotFound, exception.StatusCode);
    }

    [Fact]
    public async Task ListChanges_WithSavedChanges_ReturnsAllOfThem()
    {
        var first = await CreateChangeAsync("Patch web server");
        var second = await CreateChangeAsync("Increase disk size");

        var list = await _changeService.ListChanges(new Empty(), UnusedCallContext);

        Assert.Contains(first, list.Changes);
        Assert.Contains(second, list.Changes);
    }

    [Fact]
    public async Task ApproveChange_WhenRequested_SavesApprovedStatusAndRecordsEvent()
    {
        var created = await CreateChangeAsync("Migrate message broker");
        _auditEventRecorder.RecordedEvents.Clear();

        var approved = await ApproveChangeAsync(created.Id);

        await using var separateDbContext = _postgresDatabaseFixture.CreateChangeDbContext();
        var saved = await separateDbContext.Changes.FindAsync([created.Id], TestContext.Current.CancellationToken);
        Assert.Equal("approved", approved.Status);
        Assert.Equal("approved", saved!.Status);
        var recorded = Assert.Single(_auditEventRecorder.RecordedEvents);
        Assert.Equal("change.approved", recorded.Action);
        Assert.Equal(created.Id, recorded.ChangeId);
        Assert.Equal(2, recorded.ActorUserId);
        Assert.Equal("admin@test.com", recorded.ActorEmail);
    }

    [Fact]
    public async Task ApproveChange_WhenAlreadyApproved_ThrowsFailedPreconditionWithoutRecordingEvent()
    {
        var created = await CreateChangeAsync("Decommission old server");
        await ApproveChangeAsync(created.Id);
        _auditEventRecorder.RecordedEvents.Clear();

        var exception = await Assert.ThrowsAsync<RpcException>(() => ApproveChangeAsync(created.Id));

        Assert.Equal(StatusCode.FailedPrecondition, exception.StatusCode);
        Assert.Empty(_auditEventRecorder.RecordedEvents);
    }

    [Fact]
    public async Task ApproveChange_WithUnknownId_ThrowsNotFoundWithoutRecordingEvent()
    {
        var exception = await Assert.ThrowsAsync<RpcException>(() => ApproveChangeAsync(UnknownChangeId));

        Assert.Equal(StatusCode.NotFound, exception.StatusCode);
        Assert.Empty(_auditEventRecorder.RecordedEvents);
    }

    [Fact]
    public async Task GetChangeWithCI_WithExistingId_ReturnsConfigurationItemAndOwner()
    {
        var created = await CreateChangeAsync("Resize database");

        var found = await _changeService.GetChangeWithCI(new ChangeIdRequest { Id = created.Id }, UnusedCallContext);

        Assert.Equal(new ChangeWithCIResponse
        {
            Change = created,
            CiName = "ci-12",
            CiEnvironment = "production",
            OwnerName = "Anna Berg",
            OwnerEmail = "anna@test.com"
        }, found);
    }

    [Fact]
    public async Task GetChangeWithCI_WithUnknownId_ThrowsNotFound()
    {
        var exception = await Assert.ThrowsAsync<RpcException>(
            () => _changeService.GetChangeWithCI(new ChangeIdRequest { Id = UnknownChangeId }, UnusedCallContext));

        Assert.Equal(StatusCode.NotFound, exception.StatusCode);
        Assert.Equal("Change 999999 not found", exception.Status.Detail);
    }

    private Task<ChangeResponse> CreateChangeAsync(string title) =>
        _changeService.CreateChange(new CreateChangeRequest
        {
            Title = title,
            Description = "Planned maintenance",
            RiskLevel = "medium",
            CiId = 12,
            ActorUserId = 1,
            ActorEmail = "operator@test.com"
        }, UnusedCallContext);

    private Task<ChangeResponse> ApproveChangeAsync(int changeId) =>
        _changeService.ApproveChange(new ChangeActionRequest
        {
            Id = changeId,
            ActorUserId = 2,
            ActorEmail = "admin@test.com"
        }, UnusedCallContext);
}
