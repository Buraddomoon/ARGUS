# ADR-010: Scanner vulnerability databases downloaded by a dedicated job and mounted read-only

## Status

Accepted

## Date

2026-12-16

## Context

OSV-Scanner and Trivy need current vulnerability databases. Updating them from inside a scanner would require network access and violate the isolation defined in [ADR-008](0008-scanner-isolation.md). A database update during a scan would also make its results harder to reproduce.

## Decision

- Dedicated `scanner-db-sync` jobs download the OSV offline database, the Trivy vulnerability database and the Trivy Java DB for JAR analysis. The jobs have network access through the [shared egress guard](../overview.md#networks-and-trust) and have no access to analyzed code. They verify each download's integrity before publishing the database with its version and date.
- At startup, each execution pins the versions of the databases it uses and mounts those versions read-only. The mounted versions stay fixed until the execution ends. New versions published during the execution are available to later runs.
- Scanners run without network access. OSV-Scanner uses `--offline`. Trivy uses `--skip-db-update` for the vulnerability database and `--skip-java-db-update` for the Java DB. See [OSV-Scanner offline mode](https://google.github.io/osv-scanner/usage/offline-mode/#offline-option) and [Trivy database updates](https://trivy.dev/docs/latest/guide/configuration/db/#skip-updates).
- Record the version and date of each pinned database in execution coverage. Retain execution metadata permanently alongside the finding, including the tool, its version, and the rule or database edition used. Raw outputs expire under the [retention policy](0006-database.md#decision).

## Alternatives considered

**Online scanners.** Network access could expose analyzed data, and results would depend on when the scanner fetched the database.

## Consequences

- Scans run without network access. A scan can be reproduced with the same inputs, tool and rules while the database versions it used are still available.
- Scanner status and execution coverage show when a database is outdated.
- The deliveries that cite this decision implement it. Changes to the decision require a new ADR that supersedes this one.
