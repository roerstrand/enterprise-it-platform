using ChangeService.Bll;
using ChangeService.Bll.Dtos;
using Cmdb.Grpc;
using Grpc.Net.Client;

namespace ChangeService.Grpc.Clients;

public sealed class CmdbConfigurationItemReader : IConfigurationItemReader
{
    private readonly string _cmdbServiceAddress;

    public CmdbConfigurationItemReader(IConfiguration configuration) =>
        _cmdbServiceAddress = configuration["CMDB_SERVICE_ADDR"] ?? "localhost:50052";

    public async Task<ConfigurationItemDto> GetWithOwnerAsync(int configurationItemId)
    {
        using var channel = GrpcChannel.ForAddress($"http://{_cmdbServiceAddress}");
        var cmdbServiceClient = new CmdbService.CmdbServiceClient(channel);
        var response = await cmdbServiceClient.GetCIWithOwnerAsync(new CIIdRequest { Id = configurationItemId });

        return new ConfigurationItemDto(
            response.Ci.Name, response.Ci.Environment, response.OwnerName, response.OwnerEmail);
    }
}
