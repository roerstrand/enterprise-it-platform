using Grpc.Core;
using Microsoft.EntityFrameworkCore;
using ChangeService.Data;
using ChangeService.Dtos;
using ChangeService.Grpc;
using Grpc.Net.Client;

namespace ChangeService.Services;

public class ChangeServiceImpl : ChangeService.Grpc.ChangeService.ChangeServiceBase
{
    private readonly ChangeDbContext _db;
    private readonly IAuditEventRecorder _auditEventRecorder;

    public ChangeServiceImpl(ChangeDbContext db, IAuditEventRecorder auditEventRecorder)
    {
        _db = db;
        _auditEventRecorder = auditEventRecorder;
    }

    private static ChangeResponse ToResponse(Models.Change change) => new()
    {
        Id = change.Id,
        Title = change.Title,
        Description = change.Description,
        Status = change.Status,
        RiskLevel = change.RiskLevel,
        CiId = change.CiId
    };

    public override async Task<ChangeResponse> CreateChange(CreateChangeRequest request, ServerCallContext context)
    {
        var change = new Models.Change
        {
            Title = request.Title,
            Description = request.Description,
            RiskLevel = request.RiskLevel,
            CiId = request.CiId
        };
        _db.Changes.Add(change);
        await _db.SaveChangesAsync();

        await _auditEventRecorder.RecordChangeEventAsync(new ChangeAuditEvent(
            request.ActorUserId, request.ActorEmail, "change.created", change.Id,
            Before: null,
            After: new { title = change.Title, riskLevel = change.RiskLevel, ciId = change.CiId, status = change.Status }));

        return ToResponse(change);
    }

    public override async Task<ChangeResponse> GetChange(ChangeIdRequest request, ServerCallContext context)
    {
        var change = await _db.Changes.FindAsync(request.Id);
        if (change is null) throw new RpcException(new Status(StatusCode.NotFound, $"Change {request.Id} not found"));
        return ToResponse(change);
    }

    public override async Task<ChangeList> ListChanges(Empty request, ServerCallContext context)
    {
        var changes = await _db.Changes.ToListAsync();
        var list = new ChangeList();
        list.Changes.AddRange(changes.Select(ToResponse));
        return list;
    }

    public override async Task<ChangeResponse> ApproveChange(ChangeActionRequest request, ServerCallContext context)
    {
        var change = await _db.Changes.FindAsync(request.Id);
        if (change is null) throw new RpcException(new Status(StatusCode.NotFound, $"Change {request.Id} not found"));
        if (change.Status == "approved")
        {
            // Ingen lifecycle-graf ännu för Change (bara requested -> approved finns idag), men
            // en redan godkänd change ska inte tyst kunna "godkännas" om igen och skriva en ny audit-post.
            throw new RpcException(new Status(StatusCode.FailedPrecondition, $"Change {request.Id} is already approved"));
        }
        var previousStatus = change.Status;
        change.Status = "approved";
        await _db.SaveChangesAsync();

        await _auditEventRecorder.RecordChangeEventAsync(new ChangeAuditEvent(
            request.ActorUserId, request.ActorEmail, "change.approved", change.Id,
            Before: new { status = previousStatus },
            After: new { status = change.Status }));

        return ToResponse(change);
    }

    public override async Task<ChangeWithCIResponse> GetChangeWithCI(ChangeIdRequest request, ServerCallContext context)
    {
        var change = await _db.Changes.FindAsync(request.Id);
        if (change is null) throw new RpcException(new Status(StatusCode.NotFound, $"Change {request.Id} not found"));

        var cmdbServiceAddr = Environment.GetEnvironmentVariable("CMDB_SERVICE_ADDR") ?? "localhost:50052";
        using var channel = GrpcChannel.ForAddress($"http://{cmdbServiceAddr}");
        var cmdbClient = new Cmdb.Grpc.CmdbService.CmdbServiceClient(channel);
        var ciWithOwner = await cmdbClient.GetCIWithOwnerAsync(new Cmdb.Grpc.CIIdRequest { Id = change.CiId });

        return new ChangeWithCIResponse
        {
            Change = ToResponse(change),
            CiName = ciWithOwner.Ci.Name,
            CiEnvironment = ciWithOwner.Ci.Environment,
            OwnerName = ciWithOwner.OwnerName,
            OwnerEmail = ciWithOwner.OwnerEmail
        };

    }

}