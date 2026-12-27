using ChangeService.Bll.Dtos;
using ChangeService.Bll.Results;

namespace ChangeService.Bll;

public interface IChangeManagementService
{
    Task<ChangeDto> CreateChangeAsync(NewChangeDto newChange, ActorDto actor);
    Task<ChangeDto?> FindChangeAsync(int changeId);
    Task<ChangeWithConfigurationItemDto?> FindChangeWithConfigurationItemAsync(int changeId);
    Task<IReadOnlyList<ChangeDto>> ListChangesAsync();
    Task<ChangeResult> ApproveChangeAsync(int changeId, ActorDto actor);
}
