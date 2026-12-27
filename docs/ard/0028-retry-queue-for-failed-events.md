# ARD-0028: Retry queue and dead-letter queue for failed events

## Status
Accepted

## Date
2026-12-27

## Context
The Notification Service stops when the database is unavailable, and it discards messages it cannot read. A failed event has to be tried again later without blocking other events, and an event that never succeeds has to be kept so that the cause can be found.

## Decision
Three durable queues are used. A failed event is rejected from the main queue and moved by RabbitMQ to a retry queue, where it waits 30 seconds before it returns to the main queue. RabbitMQ counts the failures in the `x-death` header. After five failed attempts, the event is moved to a dead-letter queue. Messages that cannot be read go there directly, since another attempt gives the same result.

## Alternatives considered
- **Retry queue in RabbitMQ** — chosen; other events continue during the wait, and the count survives a restart of the service.
- **Retry inside the service** — rejected; least setup, but one failing event blocks all others and the count is lost on restart.
- **Delivery limit on a quorum queue** — rejected; almost no code, but events are redelivered without a pause, so all attempts are used up within seconds of an outage.

## Consequences
- Events can be handled in a different order than they were published.
- The main queue gets new arguments. A queue that already exists without them has to be deleted once.
- The dead-letter queue has to be monitored, since nothing reads it automatically.
