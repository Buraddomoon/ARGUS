# Changelog

Changes are tracked using [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). See [CONTRIBUTING.md](CONTRIBUTING.md#changelog) for when to add an entry.

## Unreleased

### Added

- Manual and weekly GitHub Actions workflows run the Compose smoke and pytest integration suites, verify a disposable image build, and check Chromium through Playwright.
- Fast GitHub Actions checks select Python, CLI, web and documentation jobs by changed path, cancel superseded runs, and enforce minimum line coverage for the server and shared core.
- A generated TypeScript API client for the web status page and future screens, with cursor pagination, ETag-aware edits, CSRF headers, and field-level validation messages. Regenerate both clients with `make generate`.

- Shared API dependencies for signed cursor pagination, typed filters, field-level Problem Details, stream-compatible idempotent creation and ETag preconditions.
- A shared transactional outbox for domain events, with per-consumer retries, dead letters, and internal backlog metrics.
- `make smoke` starts a disposable `core` stack, checks live readiness through the CLI and Chromium, and tears down the stack. Startup failures report service states and logs.
- The `argus version` and `argus status` commands with TOML server profiles, Rich tables and versioned JSON. Status honors explicit profiles over environment overrides and includes request IDs in API error diagnostics. It exits with code 5 when the server is unavailable and 6 when the server URL is invalid.
- A web shell with grouped navigation, dark and light themes, Brazilian Portuguese by default, and a live status page with accessible explanations for unavailable components. Caddy serves the application with a same-origin Content Security Policy.

- RQ worker and cron entrypoints in the local stack, with worker readiness, separate queue wait metrics, delayed retries, Redis reconnects for cron, and redacted JSON job logs.
- A FastAPI baseline with version metadata, redacted JSON request logs, Problem Details, health checks through Caddy, HSTS for TLS connections, and internal Prometheus metrics.
- Shared PostgreSQL models and sessions, Alembic migrations, and database triggers for insert-only history.
- A local Compose stack with healthy PostgreSQL and Redis, persistent volumes, and separate edge, backend, and scanner networks.
- Local pre-commit checks for lint, types, formatting, staged secrets, environment files and large files, installed with `make install-hooks`.
- Installable Python and pnpm workspaces, shared Make targets with optional root `.env` support for Compose, and a server module import check.
- Agent session instructions, a vulnerability disclosure policy, and GitHub pull request and issue templates.
- Documentation and ADR indexes, an ADR template, and a command to check relative documentation links.
- A testing guide with journey evidence, the performance protocol, and release acceptance criteria.
- A [product scope guide](docs/product/scope.md) with the release scope, features, interfaces, journeys, roles and glossary.
- A [functional requirements reference](docs/product/requirements.md) with stable IDs for tracing delivery and verification.
- A [non-functional requirements reference](docs/product/non-functional-requirements.md) with security controls, targets and evidence for each requirement.
- An [architecture overview](docs/architecture/overview.md) with system diagrams, module boundaries, execution flows and lifecycle states.
- Dedicated references for the [conceptual data model](docs/architecture/data-model.md) and [risk engine](docs/architecture/risk-engine.md).
- A [technology reference](docs/architecture/technology.md) for dependency versions and licenses, scanner integrations, intelligence sources and standards.
- A [STRIDE threat model](docs/security/threat-model.md) with protected assets, trust boundaries, controls, abuse cases and accepted residual risks.
- A [REST API v1 reference](docs/api/rest-v1.md) with API conventions, resource and error catalogs, examples, and web and CLI parity.
- A [CLI design guide](docs/development/cli.md) with installation, profiles, modes, commands, output formats, exit codes, results bundles and a CI example.
- A [web design guide](docs/product/web.md) covering navigation, screen content and states, interaction patterns, language and theme contrast.
- [ADR-001](docs/architecture/decisions/0001-product-scope.md) records the product scope and shared backend for the web and CLI.
- [ADR-002](docs/architecture/decisions/0002-modular-monolith.md) records the modular monolith, RQ workers, and rules for module boundaries, transactions, and cross-module reads.
- [ADR-003](docs/architecture/decisions/0003-monorepo.md) records the monorepo layout, the uv workspace and pnpm.
- [ADR-004](docs/architecture/decisions/0004-openapi-contract.md) records the shared OpenAPI contract and server-side normalization of CLI results bundles.
- [ADR-005](docs/architecture/decisions/0005-domain-model.md) records the domain model, asset identity review, and reversible asset merges.
- [ADR-006](docs/architecture/decisions/0006-database.md) records the PostgreSQL baseline, database conventions, and retention policy.
- [ADR-007](docs/architecture/decisions/0007-queues.md) records the Redis and RQ stack, queue ownership, job recovery, and scheduling with `rq cron`.
- [ADR-008](docs/architecture/decisions/0008-scanner-isolation.md) records the isolated runner, ephemeral scanner container controls, and timeout and cleanup handling.
- [ADR-009](docs/architecture/decisions/0009-untrusted-repository.md) records safe repository preparation and separate coverage for commit snapshots, Git history, and local working trees.
- [ADR-010](docs/architecture/decisions/0010-scanner-databases.md) records dedicated database sync jobs, read-only mounts and version pinning for offline scans.
- [ADR-011](docs/architecture/decisions/0011-semgrep-rules.md) records Semgrep CE with ARGUS rules, the Registry redistribution policy, and Opengrep as a future alternative.
- [ADR-012](docs/architecture/decisions/0012-fingerprints.md) records deterministic fingerprints per finding type and conservative correlation with human review.
- [ADR-013](docs/architecture/decisions/0013-severity.md) records the shared severity scale, preservation of original values, and the source requirement for CVSS.
- [ADR-014](docs/architecture/decisions/0014-risk-engine.md) records deterministic risk evaluation, versioned policies, and mandatory explanations.
- [ADR-015](docs/architecture/decisions/0015-intelligence.md) records intelligence providers, per-value provenance, and offline use of dated data.
- [ADR-016](docs/architecture/decisions/0016-lifecycle-states.md) records separate finding and remediation states, state precedence, and fix verification by equivalent coverage.
- [ADR-017](docs/architecture/decisions/0017-authentication.md) records server-side web sessions, scoped opaque tokens for the CLI and CI, and password hashing with Argon2id.
- [ADR-018](docs/architecture/decisions/0018-authorization.md) records the four authorization roles, explicit risk approval, and ownership scope for shared remediations and reporting.
- [ADR-019](docs/architecture/decisions/0019-secrets-handling.md) records how ARGUS redacts detected secrets and encrypts integration credentials with keys kept outside the database.
- [ADR-020](docs/architecture/decisions/0020-frontend.md) records the frontend stack, shareable URL filters, and when the web app clears its query cache.
- [ADR-021](docs/architecture/decisions/0021-cli.md) records the CLI stack, token storage, output and exit code compatibility, and supported platforms.
- [ADR-022](docs/architecture/decisions/0022-reports.md) records the report formats, required metadata, and export safeguards.
- [ADR-023](docs/architecture/decisions/0023-dast-scope.md) records the passive DAST policy for authorized targets in the isolated lab.
- [ADR-024](docs/architecture/decisions/0024-demo-mode.md) records the isolated demo instance, marked data seeded through shared services, and the dated offline intelligence snapshot.
- [ADR-025](docs/architecture/decisions/0025-git-workflow.md) records the `main`-only Git workflow, CI policy, and approval and publication of releases.
- [ADR-026](docs/architecture/decisions/0026-supply-chain.md) records dependency locking, artifact verification, and ARGUS's weekly repository selfscan.
- [ADR-027](docs/architecture/decisions/0027-github-integration.md) records read-only GitHub access, optional SARIF publication from the user's workflow, and a future GitHub App.
- [ADR-028](docs/architecture/decisions/0028-observability.md) records structured logs, Prometheus metrics, and health checks that work without an external monitoring stack.
- [ADR-029](docs/architecture/decisions/0029-notifications.md) records notification delivery through the shared outbox, with in-app notices, signed webhooks, optional SMTP, deduplication, and digests.
- [ADR-030](docs/architecture/decisions/0030-greenbone.md) records the XML-first Greenbone integration, read-only report retrieval over GMP, and the real-lab acceptance requirement.

### Changed

- `argus status` validates readiness responses against generated Python models. `make generate` updates both API clients, and fast CI reports which generated artifacts are out of date.
- `make up` applies pending database migrations before starting the API, worker and cron. `make smoke` verifies the database is at Alembic head.
- The architecture decision index now lists all 30 accepted records, and the documentation check verifies that every ADR contains the six template sections.
- The documentation index lists the published guides and the ADR index. The documentation check now fails when a document is missing its index row.
