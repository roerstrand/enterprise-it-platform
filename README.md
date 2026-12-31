# enterprise-it-platform

An IT service management platform with incidents, changes, a configuration database (CMDB) and an audit log. It is built as microservices in Python, C# and Rust that communicate over gRPC and RabbitMQ, with an Angular client.

![Operations dashboard in the light theme](docs/screenshots/dashboard.jpg)

**For a reviewer, good places to start:**

| Topic | Where |
|-------|-------|
| Role checks and the HTTP gateway | `gateway/api/`, `gateway/auth/` |
| Incident lifecycle and SLA rules, free of framework code | `services/incident/bll/` |
| Python services divided into gRPC, BLL and DAL | `services/` |
| Calls across services and languages | `services/*/clients/`, `services/change/ChangeService.Grpc/Clients/`, contracts in `shared/protos/` |
| Tests against a real PostgreSQL | `services/change/ChangeService.Tests/` |
| Angular theme, glass cards and session handling | `ui/angular-client/src/styles/`, `ui/angular-client/src/app/shared/`, `ui/angular-client/src/app/auth/` |
| Why it is built this way | [Architecture decisions](#architecture-decision-records-ard) |

<details>
<summary>More screenshots</summary>

The screenshots show sample data.

**Dashboard, dark theme**
![Operations dashboard in the dark theme](docs/screenshots/dashboard-dark.jpg)

**Incidents**: status, severity, SLA state and assignee
![Incident list](docs/screenshots/incidents-list.jpg)

**Incident details**: summary and suggestions from a local language model (Foundry Local), which a person accepts or ignores
![Incident details](docs/screenshots/incident-detail.jpg)
![Incident details in the dark theme](docs/screenshots/incident-detail-dark.jpg)

**Configuration items**
![Configuration items](docs/screenshots/ci-items.jpg)

**Configuration item details**: data gathered from the CMDB, Incident, Change and Audit services
![Configuration item details](docs/screenshots/ci-detail.jpg)

**Changes**
![Changes](docs/screenshots/changes.jpg)

**Audit log**: append-only, for administrators
![Audit log](docs/screenshots/audit-log.jpg)

**Login**
![Login page](docs/screenshots/login.jpg)

**Phone**

<img src="docs/screenshots/mobile.jpg" alt="Dashboard on a phone" width="300">

</details>

## Architecture

```mermaid
flowchart LR
    Client[Angular client] -->|HTTP and JWT| Gateway[FastAPI gateway]
    Gateway -->|gRPC| User[User Service<br/>Python]
    Gateway -->|gRPC| Cmdb[CMDB Service<br/>Python]
    Gateway -->|gRPC| Incident[Incident Service<br/>Python]
    Gateway -->|gRPC| Change[Change Service<br/>C# / .NET]
    Gateway -->|gRPC| Audit[Audit Service<br/>Python]
    Incident -->|gRPC| Cmdb
    Change -->|gRPC| Cmdb
    Cmdb -->|gRPC| User
    Incident -.->|summary| Llm[Local language model]
    Cmdb -.->|cache| Redis[(Redis)]
    Cmdb -.->|events| Rabbit[(RabbitMQ)]
    Rabbit -.->|ci.created| Notification[Notification Service<br/>Rust, in progress]
```

The five gRPC services store their data in one PostgreSQL database. The CMDB, Incident and Change services also record events in the Audit Service, which is left out of the diagram.

- **Notification Service (in progress):** a Rust service that reads `ci.created` events from RabbitMQ and stores one notification per event in its own schema (ARD-0023, ARD-0024). A failed event is tried again after 30 seconds, and moves to a dead-letter queue after five failed attempts (ARD-0028). Notifications are not shown in the client yet.
- **Contracts:** all calls between services use gRPC, with shared `.proto` files. The FastAPI gateway is the only HTTP entry point for the client (ARD-0005).
- **Layers:** each service gets its own folder with a gRPC layer, a business layer (BLL) and a data layer (DAL) (ARD-0029). `tests/test_layer_dependencies.py` fails if a Python layer imports one above it, or if a service imports another service.
- **Access:** JWT login with the roles admin, operator and viewer, checked on the server for each endpoint. The client only hides what a role cannot use (ARD-0006, ARD-0016).
- **Incident lifecycle:** strictly forward, open → in progress → resolved → closed (ARD-0017).
- **Audit:** an append-only log shared by the Python and C# services (ARD-0018).
- **Failures:** Redis and RabbitMQ are optional at runtime. An outage never fails a change that is already saved (ARD-0013, ARD-0014, ARD-0015). The Notification Service keeps running if the database goes down, and saves the event at a later attempt.
- **Observability:** Prometheus metrics from the gateway and the Python services, found through the Kubernetes API in the cluster (ARD-0027), and OpenTelemetry traces of the calls between the Python services in Jaeger (ARD-0008).
- **Client:** Angular 21 with Material, light and dark theme (ARD-0025), and WCAG 2.2 level AAA as the accessibility target (ARD-0026).

## Repository layout

| Folder | Content |
|--------|---------|
| `ui/angular-client/` | Angular client |
| `gateway/` | FastAPI gateway: endpoints per resource, middleware, role checks and gRPC clients |
| `services/` | One folder per service: Python (user, cmdb, incident, audit), C# (change) and Rust (notification) |
| `shared/` | `.proto` files, database setup, tokens, tracing and the audit recorder |
| `alembic/` | Database migrations for the Python services |
| `scripts/` | Sample data and tools for manual use |
| `tests/` | Tests that guard the division into layers |
| `k8s/` | Kubernetes manifests for a local cluster |
| `terraform/` | Azure resource group, container registry and GitHub Actions identity |
| `docs/ard/` | Architecture decisions |

## Architecture Decision Records (ARD)

One file per decision, numbered `000X-title.md`.

| ARD | Title | Status |
|-----|-------|--------|
| [0001](docs/ard/0001-postgresql-som-slutmal.md) | PostgreSQL as the final database | Proposed |
| [0002](docs/ard/0002-flerlagersarkitektur.md) | Layered architecture for endpoints | Accepted |
| [0003](docs/ard/0003-docker-compose-for-lokal-postgres.md) | Docker Compose for local PostgreSQL development | Accepted |
| [0004](docs/ard/0004-webbdemo-grpc-och-csp.md) | Web demo client with gRPC and strict CSP | Accepted |
| [0005](docs/ard/0005-ta-bort-rest-crud-endast-grpc.md) | Removal of REST CRUD in favor of gRPC | Accepted |
| [0006](docs/ard/0006-jwt-inloggning.md) | JWT login via gRPC | Accepted |
| [0007](docs/ard/0007-cmdb-service-configuration-items.md) | CMDB Service — Configuration Item model and gRPC contract (V1) | Accepted |
| [0008](docs/ard/0008-observability-prometheus-grafana-opentelemetry.md) | Observability — Prometheus, Grafana, OpenTelemetry (V1) | Proposed |
| [0009](docs/ard/0009-change-service-csharp-dotnet.md) | Change Service implemented in C#/.NET (first polyglot microservice) | Proposed |
| [0010](docs/ard/0010-async-first-python-services.md) | Async-first Python services | Accepted |
| [0011](docs/ard/0011-kubernetes-local-orchestration.md) | Kubernetes for local orchestration | Accepted |
| [0012](docs/ard/0012-uv-python-dependency-management.md) | uv for Python dependency management | Accepted |
| [0013](docs/ard/0013-redis-caching-cmdb.md) | Redis for read-through caching in the CMDB service | Accepted |
| [0014](docs/ard/0014-rabbitmq-ci-domain-events.md) | RabbitMQ for CI domain events | Accepted |
| [0015](docs/ard/0015-graceful-degradation-broker-cache-outages.md) | Graceful degradation when the broker or cache is unavailable | Accepted |
| [0016](docs/ard/0016-role-based-access-control.md) | Role-based access control (admin / operator / viewer) | Accepted |
| [0017](docs/ard/0017-incident-lifecycle-state-machine.md) | Incident lifecycle as an explicit state machine | Accepted |
| [0018](docs/ard/0018-audit-service.md) | Audit Service — append-only event log shared across Python and C# | Accepted |
| [0019](docs/ard/0019-terraform-azure-infrastructure.md) | Terraform-provisioned Azure infrastructure (start of the AKS migration) | Proposed |
| [0020](docs/ard/0020-require-database-url.md) | Require DATABASE_URL instead of falling back to SQLite | Accepted |
| [0021](docs/ard/0021-testcontainers-for-change-service-tests.md) | Testcontainers with PostgreSQL for Change Service tests | Accepted |
| [0022](docs/ard/0022-transactional-outbox-for-domain-events.md) | Transactional outbox for domain events | Accepted |
| [0023](docs/ard/0023-notification-service-in-rust.md) | Notification Service implemented in Rust | Accepted |
| [0024](docs/ard/0024-own-schema-for-notification-service.md) | Own PostgreSQL schema for the Notification Service | Accepted |
| [0025](docs/ard/0025-glass-card-design-system.md) | Glass card design system for the Angular client | Accepted |
| [0026](docs/ard/0026-wcag-aaa-as-accessibility-target.md) | WCAG 2.2 level AAA as the accessibility target | Accepted |
| [0027](docs/ard/0027-prometheus-discovery-through-kubernetes.md) | Prometheus finds services through the Kubernetes API | Accepted |
| [0028](docs/ard/0028-retry-queue-for-failed-events.md) | Retry queue and dead-letter queue for failed events | Accepted |
| [0029](docs/ard/0029-service-first-layered-structure.md) | One folder per service, with gRPC, BLL and DAL inside | Accepted |

New decision: copy the [template](docs/ard/0001-template.md), number it next in sequence and fill it in.

## Running locally

Requires Docker, [uv](https://docs.astral.sh/uv/), .NET 10 with `dotnet-ef`, and Node.js 24.

1. Create `.env` in the repository root. The services stop at startup without `DATABASE_URL` (ARD-0020).

   ```
   DATABASE_URL=postgresql+asyncpg://devuser:devpass@localhost:5433/microservices
   SECRET_KEY=<a long random string>
   ```

2. Start PostgreSQL, Redis, RabbitMQ, Prometheus, Grafana, Jaeger and nginx:

   ```
   docker compose up -d
   ```

3. Create the tables:

   ```
   uv run alembic upgrade head
   dotnet ef database update --project services/change/ChangeService.Dal --startup-project services/change/ChangeService.Grpc
   ```

4. Start each service in its own terminal, from the repository root:

   | Service | Command | Port |
   |---------|---------|------|
   | User | `uv run python -m services.user.grpc_api.user_server` | 50051 |
   | CMDB | `uv run python -m services.cmdb.grpc_api.cmdb_server` | 50052 |
   | Incident | `uv run python -m services.incident.grpc_api.incident_server` | 50053 |
   | Change | `dotnet run --project services/change/ChangeService.Grpc` | 50054 |
   | Audit | `uv run python -m services.audit.grpc_api.audit_server` | 50055 |
   | Gateway | `uv run uvicorn gateway.main:app --reload` | 8000 |

   The Notification Service is optional and needs [Rust](https://rustup.rs/). It does not read `.env`, so set the variables in the terminal and start it from `services/notification/`:

   ```powershell
   $env:DATABASE_URL = "postgresql://devuser:devpass@localhost:5433/microservices"
   $env:RABBITMQ_URL = "amqp://guest:guest@localhost:5672"
   cargo run
   ```

   If it stops with `PRECONDITION_FAILED`, the main queue was created by an older version. Delete it once with `docker exec enterprise-it-rabbitmq rabbitmqctl delete_queue notification_service.ci_created` and start again. Unread events in the queue are lost.

5. Optional: add sample data with `uv run python -m scripts.seed_demo_data`. **It empties the tables first.** The script lists the test users and their password.

6. Start the client and open `http://localhost:4200`:

   ```
   cd ui/angular-client
   npm ci
   npm start
   ```

Incident summaries need a language model that runs in Foundry Local. Everything else works without it.

## Tests

| Part | Command |
|------|---------|
| Python | `uv run pytest` |
| Change Service | `dotnet test --project services/change/ChangeService.Tests` (needs Docker, ARD-0021) |
| Angular client | `cd ui/angular-client && npm test -- --watch=false` |
| Notification Service | `cd services/notification && cargo test` (needs Docker) |

All four run in GitHub Actions on every pull request and on every push to `main`. The Angular job also builds the client.

## Deployment status

Nothing is running in Azure by default. The resources are removed with `terraform destroy` between sessions to avoid cost.

- **In Terraform:** the resource group, Azure Container Registry, and an identity for GitHub Actions that needs no stored secrets (ARD-0019).
- **In GitHub Actions:** all seven service images are built on every push to `main`. They are pushed to the registry only when the variable `ACR_ENABLED` is `true`. Terraform creates that variable and the `AZURE_*` variables, and uses the login from `gh auth login`.
- **Not in Terraform:** the AKS cluster and its access to the registry. The manifests in `k8s/` target a local Docker Desktop cluster and use local images. For example, the Notification Service is built with `docker build -f services/notification/Dockerfile -t notification-service:local .` and started with `kubectl apply -f k8s/notification-service.yaml`.

## Known limitations

- The services share one PostgreSQL instance, and the Python services share one schema.
- RabbitMQ events are published after the database commit, so an event can be lost if the broker is down at that moment. An outbox is decided but not built (ARD-0022).
- Nothing monitors the dead-letter queue of the Notification Service. It has to be checked by hand in the RabbitMQ management page.
- Role changes in the User Service are not recorded in the audit log.
- Grafana starts without data sources or dashboards. The Change Service and the Notification Service have no metrics or traces yet, and traces do not include the gateway.
- The Angular client has no production address for the gateway yet (`environment.prod.ts`).
- Accessibility is checked with automated tools. A review with screen reader users has not been done.
