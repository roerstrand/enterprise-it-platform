# ARD-0029: One folder per service, with gRPC, BLL and DAL inside

## Status
Accepted

## Date
2026-12-27

## Context
ARD-0002 describes a business layer between the endpoints and the repositories, but the gRPC services were built without it. Business rules, database sessions and gRPC mapping are mixed in the same files, for example `server/grpc_servers/incident_server.py` with almost 600 lines. The Python services also share the folders `repositories/` and `data/models/`, so it is hard to see what belongs to which service.

## Decision
Each service gets its own folder, and the layers are inside it:

```
services/<service>/
  grpc_api/   receives gRPC calls and maps messages, no business rules
  bll/        business rules, no gRPC and no SQL
  dal/        repositories and models, the only layer that uses the database
  tests/
```

The repository root is divided in the same way:

```
ui/angular-client/   the Angular client
gateway/             the FastAPI gateway: api, auth, middleware, schemas, grpc_clients
services/            one folder per service, each with its own Dockerfile
shared/              contracts, database setup, tokens, tracing, audit recorder
```

- Calls go in one direction: `grpc_api` → `bll` → `dal`.
- The server file creates the objects and passes them in, so each layer can be tested on its own.
- Python packages use lower case, for example `services.incident.bll`. The gRPC layer is called `grpc_api`, since the library is already called `grpc`.
- The Change Service is divided into the .NET projects `ChangeService.Grpc`, `ChangeService.Bll` and `ChangeService.Dal`. The Notification Service has the Rust modules `bll` and `dal`. The code that reads from RabbitMQ stays in `main.rs` until the retry queue (ARD-0028) is built, and then moves to a `messaging` module.
- The Angular client is the UI layer, and FastAPI is the API layer.
- One service is moved per pull request, starting with the Audit Service.

## Alternatives considered
- **One folder per service with the layers inside** — chosen; a service can be built, tested and moved out without touching the others.
- **One folder per layer for all services** (`api/`, `bll/`, `dal/`) — rejected; less work and easy to recognise, but the services stay tied together.
- **Keep the folders and only add a business layer** — rejected; lowest risk, but it stays unclear what belongs to which service.

## Consequences
- It is clear where a rule, a query or a message mapping belongs.
- Business rules can be tested without gRPC or a database.
- There are more files, and a simple call passes through three layers.
- Two structures exist side by side until every service has been moved.
- The services still share one database schema and one set of Alembic migrations. Foreign keys between tables of different services remain, for example from `incidents` to `users`.
