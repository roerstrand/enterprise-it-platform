using Microsoft.EntityFrameworkCore;
using ChangeService.Dal.Models;

namespace ChangeService.Dal;

public class ChangeDbContext : DbContext
{
    public ChangeDbContext(DbContextOptions<ChangeDbContext> options) : base(options) { }

    public DbSet<Change> Changes => Set<Change>();
}
