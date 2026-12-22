# ARD-0020: Require DATABASE_URL instead of falling back to SQLite

## Status
Accepted

## Date
2026-12-22

## Context
ARD-0001 kept SQLite as the local development database. Since ARD-0003, local development runs against PostgreSQL in Docker, but `server/data/database.py` and `server/alembic/env.py` still fell back to a SQLite file when `DATABASE_URL` was missing. A missing or misspelled variable therefore went unnoticed: the Python services wrote to a local file while the Change Service, which only supports PostgreSQL, used another database.

## Decision
`DATABASE_URL` is required. `get_database_url()` in `server/data/database_url.py` reads it and raises a `RuntimeError` naming the missing variable. Both the services and Alembic use this function. The `aiosqlite` dependency is removed. This replaces the part of ARD-0001 that kept SQLite for local development.

## Alternatives considered
- **Fail at startup when the variable is missing** — chosen; the error appears immediately and names the cause.
- **Keep the SQLite fallback and log a warning** — rejected; a warning is easy to miss and the services would still use different databases.
- **Fall back to the local PostgreSQL address** — rejected; a deployment without configuration would try to reach localhost with development credentials.

## Consequences
- A missing configuration is discovered at startup instead of through missing data.
- All services use the same database engine in every environment.
- The gRPC servers and Alembic can no longer start without a `.env` file or an environment variable.
