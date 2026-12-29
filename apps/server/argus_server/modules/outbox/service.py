"""Public publisher and idempotent consumer contracts."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

import structlog
from pydantic import JsonValue
from sqlalchemy import insert, text
from sqlalchemy.orm import Session, sessionmaker

from argus_server.modules.outbox.repository import (
    OutboxDelivery,
    OutboxEvent,
    database_now,
)
from argus_server.queues import DEFAULT_QUEUE, WORKER_QUEUES

MAX_ATTEMPTS = 5
JOB_TIMEOUT_SECONDS = 60
ENQUEUE_LEASE = timedelta(minutes=2)

logger = structlog.get_logger()


@dataclass(frozen=True, kw_only=True)
class EventEnvelope:
    id: UUID
    type: str
    aggregate: str
    version: int
    occurred_at: datetime
    payload: dict[str, JsonValue]


@dataclass(frozen=True)
class RecordedEvent:
    envelope: EventEnvelope
    recorded_order: int

    @property
    def business_order(self) -> tuple[datetime, int]:
        """Compare business timestamps with database insertion order as the tie-break."""
        return self.envelope.occurred_at, self.recorded_order


@dataclass(frozen=True, kw_only=True)
class OutboxConsumer:
    event_types: frozenset[str]
    handler: Callable[[Session, RecordedEvent], None]
    queue: str = DEFAULT_QUEUE

    def __post_init__(self) -> None:
        if self.queue not in WORKER_QUEUES:
            raise ValueError("Outbox consumers must use an ARGUS worker queue.")


def registered_consumers() -> dict[str, OutboxConsumer]:
    # Load the composition after domain services can import this contract.
    from argus_server.outbox_consumers import CONSUMERS

    return CONSUMERS


class OutboxPublisher:
    def __init__(self, session: Session) -> None:
        self.session = session

    def publish(self, event: EventEnvelope) -> None:
        """Insert the event and snapshot its recipients in the caller's transaction."""
        if event.id.version != 7:
            raise ValueError("Use a UUIDv7 for the outbox event id.")
        if not (1 <= len(event.type) <= 100 and 1 <= len(event.aggregate) <= 255):
            raise ValueError("Use an event type and a namespaced aggregate key.")
        if event.version < 1:
            raise ValueError("Use a positive event version.")
        if event.occurred_at.utcoffset() is None:
            raise ValueError("Use a timezone-aware occurred_at.")

        # Keep an uncommitted earlier publish from being overtaken for this aggregate.
        self.session.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:aggregate, 0))"),
            {"aggregate": event.aggregate},
        )
        self.session.execute(
            insert(OutboxEvent).values(
                id=event.id,
                type=event.type,
                aggregate=event.aggregate,
                version=event.version,
                occurred_at=event.occurred_at.astimezone(UTC),
                payload=event.payload,
            )
        )
        recipients = [
            {"event_id": event.id, "consumer": name, "queue": consumer.queue}
            for name, consumer in registered_consumers().items()
            if event.type in consumer.event_types
        ]
        if recipients:
            self.session.execute(insert(OutboxDelivery), recipients)


def retry_backoff(attempt: int) -> timedelta:
    return timedelta(seconds=2**attempt)


def consume_once(
    sessions: sessionmaker[Session], event_id: UUID, consumer_name: str, attempt: int
) -> bool:
    """Apply a delivery's SQL effects and record its event ID in one transaction."""
    key = (event_id, consumer_name)
    with sessions.begin() as session:
        delivery = session.get(OutboxDelivery, key, with_for_update=True)
        if (
            delivery is None
            or not delivery.pending
            or attempt != delivery.attempts + 1
            or attempt > MAX_ATTEMPTS
        ):
            return False
        # Commit the claim before calling the handler so a killed worker costs an attempt.
        delivery.attempts = attempt
        delivery.next_attempt_at = (
            database_now(session)
            + timedelta(seconds=JOB_TIMEOUT_SECONDS)
            + retry_backoff(attempt)
        )

    with sessions.begin() as session:
        delivery = session.get_one(OutboxDelivery, key, with_for_update=True)
        if not delivery.pending or delivery.attempts != attempt:
            return False
        row = session.get_one(OutboxEvent, event_id)
        event = RecordedEvent(
            EventEnvelope(
                id=row.id,
                type=row.type,
                aggregate=row.aggregate,
                version=row.version,
                occurred_at=row.occurred_at,
                payload=row.payload,
            ),
            row.recorded_order,
        )
        try:
            with session.begin_nested():
                registered_consumers()[consumer_name].handler(session, event)
        except Exception as exc:  # noqa: BLE001 - isolate arbitrary handler failures
            now = database_now(session)
            if attempt == MAX_ATTEMPTS:
                delivery.dead_lettered_at = now
            else:
                delivery.next_attempt_at = now + retry_backoff(attempt)
            logger.warning(
                "outbox_consumer_failed",
                event_id=str(event_id),
                consumer=consumer_name,
                attempt=attempt,
                exception_type=type(exc).__name__,
            )
            return False

        delivery.processed_at = database_now(session)
        return True
