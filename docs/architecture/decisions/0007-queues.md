# ADR-007: Redis 8 and RQ 3 with separate queues and rq cron

## Status

Accepted

## Date

2026-12-16

## Context

ARGUS needs timeouts, retries, cancellation, bounded concurrency and scheduling for background jobs. [ADR-002](0002-modular-monolith.md) defines the worker, runner and cron entrypoints in the same server package.

## Decision

Use RQ 3.1 with Redis 8 from the [official Redis image](https://hub.docker.com/_/redis). Valkey 9 is a compatible alternative. See the [technology reference](../technology.md#backend-and-workers).

| Consumer | Queues |
| --- | --- |
| `worker` | `scans`, `imports`, `intel`, `risk`, `notify`, `reports`, `default` |
| `runner` | `sandbox` only |

- The worker parent refreshes `argus:worker:heartbeat` with a 30-second Redis TTL. Its idle dequeue and active job monitoring intervals are 10 seconds. The key expires once no worker refreshes it, and readiness reports the worker as down. The cron queue heartbeat records job execution through RQ and does not refresh this key.
- Support job timeouts, retries and cancellation. Use `RateLimit` to cap the number of concurrent scans at two by default, with a configurable limit.
- The cron process runs both RQ schedulers. The delayed job scheduler promotes due retries across the worker queues. Both schedulers reconnect when Redis returns.
- Make jobs idempotent by key. After a restart, requeue jobs left in the RQ started registry and resume them from the last committed stage.
- Schedule recurring jobs with native `rq cron`, which supports cron expressions since RQ 2.5. [RQ 2.5 release notes](https://github.com/rq/rq/releases/tag/v2.5)
- Cron queues the outbox dispatcher on `default` every five seconds. Redis jobs carry the event ID, consumer name, and attempt number. PostgreSQL tracks enqueue acknowledgments, leases, and completion per consumer. An unclaimed send is eligible for redelivery after two minutes. A claimed job has a 60-second execution timeout and exponential backoff after failure. After five claimed attempts, a failed delivery enters the dead-letter state.
- Until the automation module's `Schedule` table is in place, the daily KEV routine runs from a static `rq cron` entry in the cron service. The delivery that introduces `Schedule` moves that entry into the table and removes the static one, so the routine never has two scheduled triggers. From then on, `Schedule` is the sole source of scheduled jobs and feeds `rq cron`.

## Alternatives considered

- **Celery.** Adds operational complexity at the current scale.
- **Dramatiq and arq.** Fit the chosen RQ ecosystem less closely.

## Consequences

- One queue stack and the built-in scheduler keep operations simple.
- Redis becomes a critical dependency. Jobs can run again, so deliveries must preserve idempotency by key and resume from committed stages.
- The deliveries that cite this decision implement it. Changes to the decision require a new ADR that supersedes this one.
