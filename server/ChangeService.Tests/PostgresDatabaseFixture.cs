using ChangeService.Data;
using Microsoft.EntityFrameworkCore;
using Testcontainers.PostgreSql;

namespace ChangeService.Tests;

public sealed class PostgresDatabaseFixture : IAsyncLifetime
{
    private readonly PostgreSqlContainer _postgreSqlContainer = new PostgreSqlBuilder("postgres:16").Build();

    public async ValueTask InitializeAsync()
    {
        await _postgreSqlContainer.StartAsync();
        await using var changeDbContext = CreateChangeDbContext();
        await changeDbContext.Database.MigrateAsync();
    }

    public ChangeDbContext CreateChangeDbContext() =>
        new(new DbContextOptionsBuilder<ChangeDbContext>()
            .UseNpgsql(_postgreSqlContainer.GetConnectionString())
            .Options);

    public ValueTask DisposeAsync() => _postgreSqlContainer.DisposeAsync();
}
