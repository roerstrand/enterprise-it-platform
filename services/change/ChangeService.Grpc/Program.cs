using ChangeService.Bll;
using ChangeService.Dal;
using ChangeService.Grpc;
using ChangeService.Grpc.Clients;
using Microsoft.EntityFrameworkCore;

var builder = WebApplication.CreateBuilder(args);

// Add services to the container.
builder.Services.AddGrpc();
builder.Services.AddDbContext<ChangeDbContext>(options => options.UseNpgsql(builder.Configuration.GetConnectionString("DefaultConnection")));
builder.Services.AddSingleton<IAuditEventRecorder, AuditServiceEventRecorder>();
builder.Services.AddSingleton<IConfigurationItemReader, CmdbConfigurationItemReader>();
builder.Services.AddScoped<IChangeRepository, ChangeRepository>();
builder.Services.AddScoped<IChangeManagementService, ChangeManagementService>();


var app = builder.Build();

app.MapGrpcService<ChangeGrpcService>();

// Configure the HTTP request pipeline.
app.MapGet("/", () => "Communication with gRPC endpoints must be made through a gRPC client. To learn how to create a client, visit: https://go.microsoft.com/fwlink/?linkid=2086909");

app.Run();

