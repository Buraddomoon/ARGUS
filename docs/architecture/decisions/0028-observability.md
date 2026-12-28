# ADR-028: Observability with JSON logs, Prometheus metrics and health checks, without a mandatory external stack

## Status

Accepted

## Date

2026-12-16

## Context

ARGUS needs to make requests, background jobs, and scans easy to diagnose while keeping the default deployment lightweight. Operators need to see whether the API is serving and which operations are available when a dependency fails. See the [architecture overview](../overview.md#observability).

## Decision

- Emit JSON application logs with `structlog`. Include `request_id`, `job_id`, and `scan_id` where applicable to correlate events. Redact sensitive data by key and pattern before emitting logs, following [ADR-019](0019-secrets-handling.md).
- Expose Prometheus metrics at `/metrics` for queues, latency, enrichment failures, and last synchronizations. Prometheus and Grafana run in their own optional Compose profile.
- Use `/health/live` to check whether the API process is alive. Readiness at `/health/ready` depends only on the API, PostgreSQL, Redis, and the worker heartbeat. Health reporting covers the database, Redis, queues, and runner, and follows the queue boundaries in [ADR-007](0007-queues.md).
- Report the runner and scanners, DAST lab, SMTP, Greenbone, and each intelligence source individually as `ok`, `degraded`, `disabled`, or `unavailable`. Their state never fails readiness. Report service health separately from operation availability. If the runner goes down while the essential components remain healthy, the API stays ready and runner-backed scans are unavailable.
- Show component health and operation availability on the web Health page and through `argus status` in the CLI.
- Assign retention to the environment. The deployment's Compose logging driver manages application log retention. ARGUS's scheduled retention and cleanup policy manages scan logs. See the [data retention policy](../data-model.md).

## Alternatives considered

**Deploy full OpenTelemetry now.** Defer the additional instrumentation and infrastructure. OpenTelemetry can be added later without breaking the existing observability interfaces.

## Consequences

- Operators can diagnose local deployments through logs, metrics, and health reports without running Prometheus or Grafana.
- Operators can keep the core available with optional integrations turned off and identify affected operations when an integration fails.
- The deliveries that cite this decision implement it. Changing the decision requires a new ADR that supersedes this one.
