# ADR-002: Modular monolith with RQ workers from the same codebase

## Status

Accepted

## Date

2026-12-16

## Context

ARGUS needs one backend for the web application and CLI. Scans and imports can take long enough to block API requests, so independent workers must handle analysis jobs. The deployment must stay simple while preserving boundaries between domains.

## Decision

- Build the modular monolith as one `argus_server` package in `apps/server` with isolated domain modules and four entrypoints: `api`, `worker`, `runner`, and `cron`. RQ workers handle analysis jobs independently of the API. See the [server modules](../overview.md#server-modules).
- Modules communicate through services and through domain events recorded in the transactional outbox. Only a module's own repository may read or write its tables. The outbox is part of the [platform foundation (#344)](https://github.com/Buraddomoon/ARGUS/issues/344).
- The application service handling a request or job opens and commits the transaction. Called module services join that transaction and never commit on their own. The outbox event is written in the same transaction as the change it describes.
- Use batched service calls such as `get_many(ids)` for cross-module reads. A call per row is prohibited. When batching is insufficient, one module owns the read projection, documents its refresh process and accepted lag, and provides a rebuild command. The owning module refreshes the projection from outbox events and shows the lag to the reader. See [read projections](../overview.md#read-projections). The [finding-list delivery (#129)](https://github.com/Buraddomoon/ARGUS/issues/129) verifies the refresh timestamp and reported lag when a projection is used.

## Alternatives considered

- **Microservices per domain.** Separate services add operational complexity with no benefit at the current scale.
- **A single process without workers.** Scans and imports would block the API.

## Consequences

- Deploy one server image with separate commands for the API, workers, runner, and scheduler.
- Module isolation requires disciplined service boundaries and an architecture test for cross-module imports. The [monorepo foundation (#46)](https://github.com/Buraddomoon/ARGUS/issues/46) configures `import-linter`, and the [fast CI workflow (#62)](https://github.com/Buraddomoon/ARGUS/issues/62) runs the test.
- The deliveries that cite this decision implement it. Any change to the decision requires a new ADR that supersedes this one.
