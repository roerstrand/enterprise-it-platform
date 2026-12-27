# ARD-0023: Notification Service implemented in Rust

## Status
Accepted

## Date
2026-12-22

## Context
The Notification Service consumes domain events from RabbitMQ (ARD-0022), stores notifications in PostgreSQL and handles retries, dead-lettering and duplicate events. The platform already contains Python and C# services that communicate only through gRPC contracts and events, so a new service can use another language without affecting the others. The language was chosen both for how well it fits the service and for its expected long-term value.

## Decision
The Notification Service is written in Rust. Candidate libraries are `tonic` for gRPC, `lapin` for RabbitMQ and `sqlx` for PostgreSQL; the final choice is made when the service is set up.

## Alternatives considered
- **Rust** — chosen; second in the JetBrains Language Promise Index 2026, the highest reported yearly growth on GitHub (Octoverse 2026), and the language most developers plan to adopt next. The type system also forces explicit handling of errors, which suits a service where events must not be lost.
- **Go** — rejected; easier to learn and common in cloud infrastructure, but ranked lower in the forecasts used.
- **TypeScript with NestJS** — rejected; ranks first in the same index, but a different direction was preferred for this service.
- **C#** — rejected; fastest to deliver, but already represented by the Change Service.
- **Java with Spring Boot** — rejected; overlaps with C# in both role and style.

## Consequences
- The steepest learning curve of the alternatives, mainly ownership and borrowing. The service is therefore kept small and built in steps.
- A third toolchain (Cargo) is added to the repository, the container builds and CI.
- Metrics, tracing and health checks need their own implementation in Rust.
- Few job advertisements in Sweden mention Rust today; the choice is a long-term investment.
