using ChangeService.Bll;
using ChangeService.Bll.Dtos;
using ChangeService.Bll.Results;
using Grpc.Core;

namespace ChangeService.Grpc;

public sealed class ChangeGrpcService : ChangeService.ChangeServiceBase
{
    private readonly IChangeManagementService _changeManagementService;

    public ChangeGrpcService(IChangeManagementService changeManagementService) =>
        _changeManagementService = changeManagementService;

    public override async Task<ChangeResponse> CreateChange(CreateChangeRequest request, ServerCallContext context)
    {
        var created = await _changeManagementService.CreateChangeAsync(
            new NewChangeDto(request.Title, request.Description, request.RiskLevel, request.CiId),
            new ActorDto(request.ActorUserId, request.ActorEmail));
        return ToResponse(created);
    }

    public override async Task<ChangeResponse> GetChange(ChangeIdRequest request, ServerCallContext context)
    {
        var change = await _changeManagementService.FindChangeAsync(request.Id) ?? throw NotFound(request.Id);
        return ToResponse(change);
    }

    public override async Task<ChangeList> ListChanges(Empty request, ServerCallContext context)
    {
        var changes = await _changeManagementService.ListChangesAsync();
        return new ChangeList { Changes = { changes.Select(ToResponse) } };
    }

    public override async Task<ChangeResponse> ApproveChange(ChangeActionRequest request, ServerCallContext context)
    {
        var result = await _changeManagementService.ApproveChangeAsync(
            request.Id, new ActorDto(request.ActorUserId, request.ActorEmail));

        return result.Status switch
        {
            ChangeResultStatus.Ok => ToResponse(result.Change!),
            ChangeResultStatus.AlreadyApproved => throw new RpcException(
                new Status(StatusCode.FailedPrecondition, $"Change {request.Id} is already approved")),
            _ => throw NotFound(request.Id)
        };
    }

    public override async Task<ChangeWithCIResponse> GetChangeWithCI(ChangeIdRequest request, ServerCallContext context)
    {
        var found = await _changeManagementService.FindChangeWithConfigurationItemAsync(request.Id)
            ?? throw NotFound(request.Id);

        return new ChangeWithCIResponse
        {
            Change = ToResponse(found.Change),
            CiName = found.ConfigurationItem.Name,
            CiEnvironment = found.ConfigurationItem.Environment,
            OwnerName = found.ConfigurationItem.OwnerName,
            OwnerEmail = found.ConfigurationItem.OwnerEmail
        };
    }

    private static RpcException NotFound(int changeId) =>
        new(new Status(StatusCode.NotFound, $"Change {changeId} not found"));

    private static ChangeResponse ToResponse(ChangeDto change) => new()
    {
        Id = change.Id,
        Title = change.Title,
        Description = change.Description,
        Status = change.Status,
        RiskLevel = change.RiskLevel,
        CiId = change.ConfigurationItemId
    };
}
