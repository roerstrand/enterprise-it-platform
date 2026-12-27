using ChangeService.Bll;
using ChangeService.Bll.Dtos;

namespace ChangeService.Tests;

public sealed class StubConfigurationItemReader : IConfigurationItemReader
{
    public Task<ConfigurationItemDto> GetWithOwnerAsync(int configurationItemId) =>
        Task.FromResult(new ConfigurationItemDto(
            $"ci-{configurationItemId}", "production", "Anna Berg", "anna@test.com"));
}
