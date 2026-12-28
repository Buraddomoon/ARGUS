# ADR-029: Notifications through a transactional outbox with in-app, signed webhook and optional SMTP

## Status

Accepted

## Date

2026-12-16

## Context

ARGUS needs reliable notifications without duplicate notices or a paid delivery service. A domain change must still produce its event if the request or worker fails after the change commits.

## Decision

- Use the shared transactional outbox from the platform foundation, as defined in [ADR-002](0002-modular-monolith.md). Write each domain event in the same database transaction as the change it describes. The dispatcher delivers events at least once to idempotent consumers, including risk recalculation, fix verification, and notifications. The foundation outbox is the sole outbox for notifications.
- Always provide the in-app channel. Delivery rules and recipient preferences govern the optional channels. Send webhooks only to allowlisted URLs through the [shared egress guard](../overview.md#contracts) for server-side request forgery (SSRF) protection. Sign webhook requests with HMAC and retry failed deliveries with backoff. SMTP is optional and uses the configured server through the same guard. Use Mailpit for SMTP in development.
- Handle redelivery of the same event by recording the event ID each consumer has applied. Separately, suppress equivalent notices from distinct events within the same window. Scope the business deduplication key by rule, recipient, and window, using the notification type and target subject to identify equivalent notices. Aggregate related notices into a digest per recipient, type, and window.
- Follow the [outbound data policy](../../product/non-functional-requirements.md#non-functional-requirements) (`RNF-SEC-20`). Authorized users can see notice details in ARGUS. Webhook and email payloads may carry a generic alert and a link to the notification center that requires normal ARGUS authentication and authorization. Keep source code, secrets, and finding details out of external payloads. Keep detected secret values out of every channel, as required by [ADR-019](0019-secrets-handling.md).

## Alternatives considered

**Send directly within the request.** A failure after the domain change commits can lose the notification before it is sent.

## Consequences

- At-least-once delivery can repeat an event or a delivery attempt. Receivers must be idempotent. The event ID handles consumer retries, and the window key suppresses equivalent notices for each recipient within the window.
- Delivery evidence must name `RNF-SEC-20` and show what each channel can carry.
- The deliveries that cite this decision implement the outbox, channels, preferences, and aggregation. Changing the decision requires a new ADR that supersedes this one.
