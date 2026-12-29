# ADR-002: Modular monolith with RQ workers from the same codebase

## Status

Accepted

## Date

2026-12-16

## Context

ARGUS needs one backend for the web application and CLI. Scans and imports can take long enough to block API requests, so independent workers must handle analysis jobs. The deployment must stay simple while preserving boundaries between domains.

## Decision

- Build the modular monolith as one `argus_server` package in `apps/server` with isolated domain modules and four entrypoints: `api`, `worker`, `runner`, and `cron`. RQ workers handle analysis jobs independently of the API. See the [server modules](../overview.md#server-modules).
- Modules communicate through services and through domain events recorded in the transactional outbox. Only a module's own repository may read or write its tables. The outbox is part of the platform foundation.
- The application service handling a request or job opens and commits the transaction. Called module services join that transaction and never commit on their own. The outbox event is written in the same transaction as the change it describes.
- Publish through `OutboxPublisher(session).publish(event)` with a UUIDv7, type, version, timezone-aware `occurred_at`, JSON payload, and a namespaced aggregate key. PostgreSQL records insertion order and snapshots the registered recipients in the same transaction. Publishers writing several aggregates in one transaction acquire their aggregate locks in a consistent order.
- The worker dispatches new events in insertion order for each aggregate. Each event and consumer pair has its own delivery record. The consumer helper commits the handler's SQL effects and the processed event ID together. Handlers own business-time precedence. They receive the event's `occurred_at` and the recorded order for tie-breaking, as described in [events out of order](../overview.md#events-out-of-order).
- Use batched service calls such as `get_many(ids)` for cross-module reads. A call per row is prohibited. When batching is insufficient, one module owns the read projection, documents its refresh process and accepted lag, and provides a rebuild command. The owning module refreshes the projection from outbox events and shows the lag to the reader. See [read projections](../overview.md#read-projections).

## Alternatives considered

- **Microservices per domain.** Separate services add operational complexity with no benefit at the current scale.
- **A single process without workers.** Scans and imports would block the API.

## Consequences

- Deploy one server image with separate commands for the API, workers, runner, and scheduler.
- Module isolation requires disciplined service boundaries and an architecture test for cross-module imports. `import-linter` defines the rules and CI runs the test.
- The deliveries that cite this decision implement it. Any change to the decision requires a new ADR that supersedes this one.
