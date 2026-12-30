Python source for the ARGUS server.

## Shared API conventions

[REST API v1](../../../docs/api/rest-v1.md#conventions) defines the wire format. Route implementations use the shared dependencies as follows.

- Subclass `ListParameters` to declare filters. Build the route dependency with `list_query_dependency` and its public sort allowlist. Provide a stable, random signing key shared across API instances. Apply authorization, filters and the `as_of` cutoff to the SQLAlchemy query, then apply `seek`, `order_by` and a `limit + 1` query limit. Pass those rows to `finish` with the public UUID and the selected public sort values.
- Use `idempotency_key` on a creation route and call `IdempotentRequest.execute` with the authorized principal's stable UUID. Use its session for the creation, any transactional outbox writes and the expired replay lookup. The receipt stores only digests of the key and request body. The receipt also stores the original JSON for recovery during the replay window and clears that snapshot on an expired replay. Use it for response bodies suitable for durable storage. The migration can be downgraded while its receipt table is empty.
- Use `strong_etag` on the representation returned to the client. Call `EditPrecondition.check` from the transaction that checks and updates the current version, using a row lock or equivalent concurrency control.
