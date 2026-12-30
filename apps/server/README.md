Installable server package shared by the API, workers, runner and scheduler.

## Worker and cron

With Redis running, use `uv run --locked argus-worker` and
`uv run --locked argus-cron` in separate processes. Set `ARGUS_REDIS_URL` in
their environments to the same Redis database the API uses. Outside Compose,
the default is `redis://localhost:6379/0`.

The worker consumes `scans`, `imports`, `intel`, `risk`, `notify`, `reports`
and `default`. The `sandbox` queue is reserved for the runner, as described in
[ADR-007](../../docs/architecture/decisions/0007-queues.md). Run one cron
process per stack. It enqueues `argus-queue-heartbeat` on `default` at startup
and every 60 seconds, with a 45-second queue TTL. A completed probe stores
its UTC execution timestamp in its RQ result for five minutes. The cron
process also promotes due delayed retries on every worker queue. Both
schedulers resume when Redis returns after a connection outage. Worker and
cron emit JSON logs with redaction through the shared server logging setup.

## Database and migrations

The local Compose stack runs `migrate` from the server image after PostgreSQL is
healthy. The API, worker and cron start once Alembic has upgraded the database
to head. See the [local Compose setup](../../infra/README.md) for revision
checks and failure logs.

Outside Compose, use PostgreSQL 18 and set `ARGUS_DATABASE_URL` in the process
environment to a `postgresql+psycopg://` connection URL. Percent-encode special
characters in the URL's credentials. Alembic reads the process environment and
does not load `.env`. Run these commands from the repository root after
`uv sync --locked`.

```bash
uv run --locked alembic upgrade head
uv run --locked alembic current
```

The [data model](../../docs/architecture/data-model.md) and
[ADR-006](../../docs/architecture/decisions/0006-database.md) define the conventions.
Use `argus_server.database.base.Base` for domain models and select the shared UUIDv7 and
timestamp mixins as needed. Use `CreatedAtMixin` for append-only rows and
`TimestampMixin` when SQLAlchemy should also update `updated_at`. For raw SQL
updates, set `updated_at` explicitly. Use timezone-aware inputs, and convert UTC
values to the reader's time zone at the presentation boundary.

Use `create_database_engine` and `create_session_factory` from
`argus_server.database.session`. The engine configures PostgreSQL sessions for
UTC. Open and commit transactions at the application service boundary with
`session_factory.begin()`.

Register new model metadata in the Alembic environment when adding models.
Name each `CHECK` by its purpose, such as `state_values`, so the naming
convention supplies the table prefix. Represent enums with `Text` and a named
`CHECK`. Use PostgreSQL `JSONB` with the documented size limit for observation originals.

Review generated revisions before applying them. After creating an insert-only
table in a revision, call `create_insert_only_trigger` from
`argus_server.database.migration_helpers`. Dropping the table removes the
trigger. If a downgrade keeps the table, use `drop_insert_only_trigger`.
Give every revision a downgrade where possible. For an irreversible change,
raise in `downgrade()` with an explanation and describe the recovery path.
A generated downgrade without operations raises until you supply the reversal
or replace the placeholder with the reason it is irreversible.

### Verify against Compose PostgreSQL

The test overlay publishes PostgreSQL to a random loopback port for a
disposable Compose project. The integration fixtures create and drop
separate databases using the configured role. The normal stack publishes no
PostgreSQL port.

```bash
export POSTGRES_USER=argus POSTGRES_DB=argus
export POSTGRES_PASSWORD="$(openssl rand -hex 24)"
migration_project="argus-migrations-$(openssl rand -hex 4)"
migration_compose() {
    docker compose --project-directory . -p "$migration_project" \
        -f infra/compose.yml -f tests/integration/compose.postgres.yml --profile core "$@"
}
migration_compose up -d --wait postgres
address="$(migration_compose port postgres 5432)"
export ARGUS_TEST_DATABASE_URL="postgresql+psycopg://argus:${POSTGRES_PASSWORD}@${address}/argus"
uv run --locked pytest -m integration tests/integration/test_database.py
migration_compose down --volumes
unset ARGUS_TEST_DATABASE_URL POSTGRES_PASSWORD POSTGRES_USER POSTGRES_DB
```

## Transactional outbox

Outside Compose, apply the database migrations before starting dispatch. Use `EventEnvelope`,
`OutboxPublisher` and `OutboxConsumer` from
`argus_server.modules.outbox.service`. Pass an event with a `uuid7()` ID, a
namespaced aggregate key such as `<module>:<id>`, and an aware business
timestamp to `OutboxPublisher(session).publish(event)` in the same transaction
as the change. Keep event type names stable and bounded, and keep secrets out
of payloads.

Register each consumer with a stable name, its subscribed types, and a handler
in `argus_server.outbox_consumers`. The delivery records snapshot the registry
when the event is published. Keep each registration until its pending deliveries
finish. A handler receives a session and a `RecordedEvent`.
Use its session for SQL effects and let the outbox commit them with the
processed event ID. Use `business_order` to compare the event timestamp and
database sequence with the current projection inside that transaction. Keep
late events in history when the domain records history. External effects need
their own idempotency keyed by event ID.

Cron submits the dispatcher and the worker sends initial deliveries in recorded
order. Compose restarts the worker after an unexpected exit so persisted
deliveries can resume. Queues and retries can change when each consumer runs.
The internal `/metrics` endpoint reports `argus_outbox_pending_events`,
`argus_outbox_oldest_event_age_seconds`, `argus_outbox_retries_total`, and
`argus_outbox_dead_letters_total`. Pending includes events awaiting initial
dispatch or at least one consumer. Retry and dead-letter counts are per event
type and reflect persisted consumer attempts and terminal failures.
Configured event types are exposed with zero counters before their first retry
or dead letter.

### Verify outbox delivery with Compose PostgreSQL and Redis

Use a new disposable Compose project and add
`-f tests/integration/compose.outbox.yml` to the Compose command above. Start
`postgres redis` and export `ARGUS_TEST_DATABASE_URL` as above. The Redis
overlay publishes a random loopback port. With the same Compose command as
`migration_compose`, run the outbox suite as follows.

```bash
export ARGUS_TEST_REDIS_URL="redis://$(migration_compose port redis 6379)/0"
uv run --locked pytest -m integration tests/integration/test_outbox.py
migration_compose down --volumes
unset ARGUS_TEST_DATABASE_URL ARGUS_TEST_REDIS_URL POSTGRES_PASSWORD POSTGRES_USER POSTGRES_DB
```
