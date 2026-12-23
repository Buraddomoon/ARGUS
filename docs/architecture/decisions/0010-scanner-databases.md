# ADR-010: Scanner vulnerability databases downloaded by a dedicated job and mounted read-only

## Status

Accepted

## Date

2026-12-16

## Context

OSV-Scanner and Trivy need current vulnerability databases. Updating them from inside a scanner would require network access and violate the isolation defined in [ADR-008](0008-scanner-isolation.md). A database update during a scan would also make its results harder to reproduce.

## Decision

- Dedicated `scanner-db-sync` jobs download the OSV offline database and the Trivy vulnerability database. The jobs have network access through the [shared egress guard](../overview.md#networks-and-trust) and have no access to analyzed code. They verify each download's integrity before publishing the database with its version and date.
- At startup, each execution pins the database version it will use and mounts that version read-only. A newer version published during the execution is available to later runs while the mounted version stays fixed until the execution ends.
- Scanners run without network access. OSV-Scanner uses `--offline`, and Trivy uses `--skip-db-update` for the vulnerability database. See [OSV-Scanner offline mode](https://google.github.io/osv-scanner/usage/offline-mode/#offline-option) and [Trivy database updates](https://trivy.dev/docs/latest/guide/configuration/db/#skip-updates).
- Record the pinned database version in execution coverage. Retain execution metadata permanently alongside the finding, including the tool, its version, and the rule or database edition used. Raw outputs expire under the [retention policy](https://github.com/Buraddomoon/ARGUS/issues/253).

## Alternatives considered

**Online scanners.** Network access could expose analyzed data, and results would depend on when the scanner fetched the database.

## Consequences

- Scans run without network access and are reproducible when rerun with the same inputs, tool, rules and database version.
- Scanner status and execution coverage show when the database is outdated.
- The deliveries that cite this decision implement it. Changes to the decision require a new ADR that supersedes this one.
