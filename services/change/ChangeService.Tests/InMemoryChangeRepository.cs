using ChangeService.Dal;
using ChangeService.Dal.Models;

namespace ChangeService.Tests;

public sealed class InMemoryChangeRepository : IChangeRepository
{
    private readonly List<Change> _changes = [];

    public int SaveCount { get; private set; }

    public Task AddAsync(Change change)
    {
        change.Id = _changes.Count + 1;
        _changes.Add(change);
        return SaveAsync();
    }

    public Task<Change?> FindAsync(int changeId) =>
        Task.FromResult(_changes.Find(change => change.Id == changeId));

    public Task<IReadOnlyList<Change>> ListAsync() => Task.FromResult<IReadOnlyList<Change>>(_changes);

    public Task SaveAsync()
    {
        SaveCount++;
        return Task.CompletedTask;
    }
}
