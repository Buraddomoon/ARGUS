# Architecture decisions

Use the [ADR template](0000-template.md) when recording a decision. When a decision changes, write a new ADR and keep the previous file with status Superseded. In this index, set the old row's status to Superseded and link it to the successor's row.

| ADR | Title | Path | Status |
| --- | --- | --- | --- |
| <a name="adr-001"></a>ADR-001 | One ARGUS product joining the unified scanner and risk management, with web and CLI | [`0001-product-scope.md`](0001-product-scope.md) | Accepted |
| <a name="adr-002"></a>ADR-002 | Modular monolith with RQ workers from the same codebase | [`0002-modular-monolith.md`](0002-modular-monolith.md) | Accepted |
| <a name="adr-003"></a>ADR-003 | Monorepo with uv workspace and pnpm | [`0003-monorepo.md`](0003-monorepo.md) | Accepted |
| <a name="adr-004"></a>ADR-004 | Web and CLI share one OpenAPI; the local CLI uploads raw outputs and the server renormalizes | [`0004-openapi-contract.md`](0004-openapi-contract.md) | Accepted |
| <a name="adr-005"></a>ADR-005 | Domain model separating catalog, observation, finding, risk, remediation and exception | [`0005-domain-model.md`](0005-domain-model.md) | Accepted |
| <a name="adr-006"></a>ADR-006 | PostgreSQL 18, SQLAlchemy 2.1 and Alembic with UUIDv7, UTC and JSONB for originals | [`0006-database.md`](0006-database.md) | Accepted |
| <a name="adr-007"></a>ADR-007 | Redis 8 and RQ 3 with separate queues and rq cron | [`0007-queues.md`](0007-queues.md) | Accepted |
| <a name="adr-008"></a>ADR-008 | Scanners in ephemeral containers through an isolated runner | [`0008-scanner-isolation.md`](0008-scanner-isolation.md) | Accepted |
| <a name="adr-009"></a>ADR-009 | The analyzed repository is untrusted | [`0009-untrusted-repository.md`](0009-untrusted-repository.md) | Accepted |
| <a name="adr-010"></a>ADR-010 | Scanner vulnerability databases downloaded by a dedicated job and mounted read-only | [`0010-scanner-databases.md`](0010-scanner-databases.md) | Accepted |
| <a name="adr-011"></a>ADR-011 | Semgrep CE as the SAST engine with own rules; the Registry is never redistributed; Opengrep as an alternative | [`0011-semgrep-rules.md`](0011-semgrep-rules.md) | Accepted |
| <a name="adr-012"></a>ADR-012 | Deterministic fingerprints per type and conservative correlation | [`0012-fingerprints.md`](0012-fingerprints.md) | Accepted |
| <a name="adr-013"></a>ADR-013 | Normalized severity scale preserving the original, with no fictitious CVSS | [`0013-severity.md`](0013-severity.md) | Accepted |
| <a name="adr-014"></a>ADR-014 | Deterministic, rule- and factor-based risk engine with a versioned policy and mandatory explanation | [`0014-risk-engine.md`](0014-risk-engine.md) | Accepted |
| <a name="adr-015"></a>ADR-015 | Intelligence sources with local cache, per-value provenance and offline operation | [`0015-intelligence.md`](0015-intelligence.md) | Accepted |
| <a name="adr-016"></a>ADR-016 | Linked finding and remediation states, and verification by equivalent coverage | [`0016-lifecycle-states.md`](0016-lifecycle-states.md) | Accepted |
| <a name="adr-017"></a>ADR-017 | Server-side web sessions and scoped opaque tokens for CLI/CI, with Argon2id | [`0017-authentication.md`](0017-authentication.md) | Accepted |
| <a name="adr-018"></a>ADR-018 | RBAC with four roles, fine-grained permissions and ownership scope | [`0018-authorization.md`](0018-authorization.md) | Accepted |
| <a name="adr-019"></a>ADR-019 | Detected secrets are never persisted; integration credentials are encrypted | [`0019-secrets-handling.md`](0019-secrets-handling.md) | Accepted |
| <a name="adr-020"></a>ADR-020 | Frontend with React 19, Vite, strict TypeScript, Tailwind 4, shadcn/ui and TanStack | [`0020-frontend.md`](0020-frontend.md) | Accepted |
| <a name="adr-021"></a>ADR-021 | CLI with Typer, Rich and Textual; token in the keyring; stable outputs and exit codes | [`0021-cli.md`](0021-cli.md) | Accepted |
| <a name="adr-022"></a>ADR-022 | Reports with autoescaped Jinja2, PDF with WeasyPrint and protected CSV | [`0022-reports.md`](0022-reports.md) | Accepted |
| <a name="adr-023"></a>ADR-023 | DAST only as baseline/passive on authorized lab targets in an isolated network | [`0023-dast-scope.md`](0023-dast-scope.md) | Accepted |
| <a name="adr-024"></a>ADR-024 | Demo mode through the same services, marked data and an intelligence snapshot with provenance | [`0024-demo-mode.md`](0024-demo-mode.md) | Accepted |
| <a name="adr-025"></a>ADR-025 | Git flow on main only for now, one branch and pull request per issue, economical CI and the existing public repository | [`0025-git-workflow.md`](0025-git-workflow.md) | Accepted |
| <a name="adr-026"></a>ADR-026 | Supply chain of ARGUS itself: locked versions, digests, signatures and dogfooding | [`0026-supply-chain.md`](0026-supply-chain.md) | Accepted |
| <a name="adr-027"></a>ADR-027 | GitHub through a read-only fine-grained token; GitHub App as an evolution | [`0027-github-integration.md`](0027-github-integration.md) | Accepted |
| <a name="adr-028"></a>ADR-028 | Observability with JSON logs, Prometheus metrics and health checks, without a mandatory external stack | [`0028-observability.md`](0028-observability.md) | Accepted |
| <a name="adr-029"></a>ADR-029 | Notifications through a transactional outbox with in-app, signed webhook and optional SMTP | [`0029-notifications.md`](0029-notifications.md) | Accepted |
| <a name="adr-030"></a>ADR-030 | Greenbone: import exported XML first and read over GMP, never starting scans | [`0030-greenbone.md`](0030-greenbone.md) | Accepted |
