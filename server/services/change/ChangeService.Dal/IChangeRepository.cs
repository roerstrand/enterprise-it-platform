using ChangeService.Dal.Models;

namespace ChangeService.Dal;

public interface IChangeRepository
{
    Task AddAsync(Change change);
    Task<Change?> FindAsync(int changeId);
    Task<IReadOnlyList<Change>> ListAsync();
    Task SaveAsync();
}
