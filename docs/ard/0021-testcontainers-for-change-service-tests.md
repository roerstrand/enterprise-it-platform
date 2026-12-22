# ARD-0021: Testcontainers with PostgreSQL for Change Service tests

## Status
Accepted

## Date
2026-12-22

## Context
The Change Service had no automated tests. Its behaviour depends on EF Core, on migrations written for PostgreSQL, and on audit events sent to the Audit Service. A test database is needed that shows whether the service works in the environment it runs in.

## Decision
The tests in `server/ChangeService.Tests` run against PostgreSQL 16 in a container started by Testcontainers. The schema is created by the real EF Core migrations. Audit events are recorded through `IAuditEventRecorder`, which the tests replace with an in-memory recorder, so the Audit Service does not need to run.

## Alternatives considered
- **Testcontainers with PostgreSQL** — chosen; same database engine and migrations as in operation.
- **SQLite in memory** — rejected; faster and without Docker, but a different engine, and it contradicts ARD-0020.
- **EF Core InMemory provider** — rejected; simplest to set up, but it is not a relational database and does not run migrations.

## Consequences
- A broken migration or a PostgreSQL-specific error is caught by the tests.
- Docker must be running to execute the tests, locally and in CI.
- The first run takes longer, since the PostgreSQL image has to be downloaded.
- The gRPC call from the Change Service to the CMDB Service is not covered by these tests.
