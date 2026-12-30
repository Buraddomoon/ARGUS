# ADR-006: PostgreSQL 18, SQLAlchemy 2.1 and Alembic with UUIDv7, UTC and JSONB for originals

## Status

Accepted

## Date

2026-12-16

## Context

ARGUS needs referential integrity and transactions across records, analytical queries over normalized data, and a durable history of findings and decisions. Scanner and import originals preserve the source detail needed to explain an observation. Keeping every original indefinitely would make storage and recovery costs grow with the volume of incoming data. See the [conceptual data model](../data-model.md).

## Decision

Use PostgreSQL 18 with typed SQLAlchemy 2.1 models and versioned Alembic migrations. Use a shared naming convention for database constraints. Re-evaluate PostgreSQL 19.0 before v1.0. It had been available for less than a month when this decision was made. [PostgreSQL 19 release announcement](https://www.postgresql.org/about/news/postgresql-19-released-3449/)

- Use UUIDv7 primary keys and `timestamptz` for timestamps, with UTC as the application and database session convention.
- Store enumerated values as `text` with `CHECK` constraints.
- Enforce insert-only history tables with database triggers that reject updates and deletes.

| Data class | Storage and retention |
| --- | --- |
| Originals with retention | Store observation originals in size-limited `JSONB`, with an initial cap of 64 KiB per observation. Store large raw data as artifacts outside the database, subject to a per-execution cap and retention. |
| Permanent minimal evidence | Keep the hash, size, format version and normalized fields that explain the result after the original expires. |
| Immutable history | Keep historical records permanently in insert-only tables, including finding history, risk assessments, audit events and decisions. |

Exclude detected secret values from all three classes before persistence, including the originals and raw artifacts. [ADR-019](README.md#adr-019)

## Alternatives considered

- **MongoDB.** The application would have to enforce referential integrity across aggregates within multi-document transactions. [MongoDB data consistency](https://www.mongodb.com/docs/manual/data-modeling/data-consistency/#referential-integrity)
- **SQLite.** Writes are serialized, which provides insufficient write concurrency for ARGUS workers. [SQLite isolation](https://www.sqlite.org/isolation.html)

## Consequences

- Review Alembic migrations with every model change.
- The local Compose stack applies pending Alembic migrations through a one-shot service on the server image. It waits for healthy PostgreSQL, then gates API, worker and cron startup on a successful upgrade to head.
- The caps and retention bound original data. Measure the growth of permanent history and the other data classes separately. Retention cleanup applies the limits and records rows and bytes per day and index sizes by class. Backup and restore testing measures the restore time for a stated volume.
- The deliveries that cite this decision implement it. Changes to the decision require a new ADR that supersedes this one.
