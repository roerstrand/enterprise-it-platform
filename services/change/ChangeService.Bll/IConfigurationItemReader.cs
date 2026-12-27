using ChangeService.Bll.Dtos;

namespace ChangeService.Bll;

public interface IConfigurationItemReader
{
    Task<ConfigurationItemDto> GetWithOwnerAsync(int configurationItemId);
}
