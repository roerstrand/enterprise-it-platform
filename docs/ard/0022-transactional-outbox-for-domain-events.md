# ARD-0022: Transactional outbox for domain events

## Status
Accepted

## Date
2026-12-22

## Context
A Notification Service needs events from the Incident Service and the Change Service. Events are currently published directly after the database commit (ARD-0014, `ci.created`). If RabbitMQ is unavailable at that moment, the change is saved but the event is lost permanently. A lost notification about a critical incident or a missed SLA deadline cannot be detected afterwards.

## Decision
A service that publishes domain events writes the event to an outbox table in the same database transaction as the change itself. A background job in the service reads unpublished events, sends them to RabbitMQ and marks them as published once the broker has confirmed them. The Incident Service is first, followed by the Change Service. `ci.created` keeps its current behaviour until the CMDB Service is moved to the same pattern.

## Alternatives considered
- **Transactional outbox** — chosen; no event is lost when the broker is down, and services stay independent of their consumers.
- **Publish directly after the commit** — rejected; least code, but events disappear when the broker is unavailable.
- **The Notification Service polls the other services over gRPC** — rejected; tighter coupling, delayed notifications and load that grows with the number of services.

## Consequences
- An event can be delivered more than once, for example if the service stops between sending and marking. Every event therefore needs a unique ID, and consumers must ignore IDs they have already handled.
- Each publishing service gets an additional table and a background job.
- With several replicas, the job must lock the rows it reads so that two replicas do not send the same event.
- Published events need to be cleaned up regularly.
