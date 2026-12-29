using ChangeService.Dal.Models;
using Microsoft.EntityFrameworkCore;

namespace ChangeService.Dal;

public sealed class ChangeRepository : IChangeRepository
{
    private readonly ChangeDbContext _changeDbContext;

    public ChangeRepository(ChangeDbContext changeDbContext) => _changeDbContext = changeDbContext;

    public Task AddAsync(Change change)
    {
        _changeDbContext.Changes.Add(change);
        return SaveAsync();
    }

    public async Task<Change?> FindAsync(int changeId) => await _changeDbContext.Changes.FindAsync(changeId);

    public async Task<IReadOnlyList<Change>> ListAsync() => await _changeDbContext.Changes.ToListAsync();

    public Task SaveAsync() => _changeDbContext.SaveChangesAsync();
}
