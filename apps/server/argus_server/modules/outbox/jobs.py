"""Dispatch persisted outbox deliveries and run consumers on RQ."""

from collections import defaultdict
from uuid import UUID

from redis import Redis
from rq import Queue, get_current_job
from sqlalchemy import select, text
from sqlalchemy.orm import Session, sessionmaker

from argus_server.database.session import create_database_engine, create_session_factory
from argus_server.modules.outbox.repository import (
    OutboxDelivery,
    OutboxEvent,
    database_now,
)
from argus_server.modules.outbox.service import (
    ENQUEUE_LEASE,
    JOB_TIMEOUT_SECONDS,
    MAX_ATTEMPTS,
    consume_once,
)
from argus_server.settings import Settings

DISPATCH_BATCH_SIZE = 100
OUTBOX_DISPATCH_JOB = "argus-outbox-dispatch"


def enqueue_delivery(
    session: Session, redis: Redis, event: OutboxEvent, delivery: OutboxDelivery
) -> None:
    Queue(delivery.queue, connection=redis).enqueue_call(
        run_consumer,
        args=(str(event.id), delivery.consumer, delivery.attempts + 1),
        timeout=JOB_TIMEOUT_SECONDS,
        result_ttl=0,
    )
    delivery.dispatched_at = database_now(session)
    delivery.next_attempt_at = delivery.dispatched_at + ENQUEUE_LEASE
    event.attempts += 1


def dispatch_pending(sessions: sessionmaker[Session], redis: Redis) -> None:
    with sessions.begin() as session:
        # One dispatcher at a time preserves initial send order across worker processes.
        if not session.scalar(text("SELECT pg_try_advisory_xact_lock(42761, 1)")):
            return
        now = database_now(session)
        retries = session.execute(
            select(OutboxEvent, OutboxDelivery)
            .join(OutboxDelivery)
            .where(
                OutboxEvent.dispatched_at.is_not(None),
                OutboxDelivery.processed_at.is_(None),
                OutboxDelivery.dead_lettered_at.is_(None),
                OutboxDelivery.next_attempt_at <= now,
            )
            .order_by(OutboxDelivery.next_attempt_at, OutboxEvent.recorded_order)
            .limit(DISPATCH_BATCH_SIZE)
            .with_for_update(of=OutboxDelivery, skip_locked=True)
        ).all()
        for event, delivery in retries:
            if delivery.attempts >= MAX_ATTEMPTS:
                # A hard exit on the last attempt leaves no Python exception to record.
                delivery.dead_lettered_at = now
            else:
                enqueue_delivery(session, redis, event, delivery)

        events = session.scalars(
            select(OutboxEvent)
            .where(OutboxEvent.dispatched_at.is_(None))
            .order_by(OutboxEvent.recorded_order)
            .limit(DISPATCH_BATCH_SIZE)
        ).all()
        if not events:
            return

        pending_by_event: dict[UUID, list[OutboxDelivery]] = defaultdict(list)
        for delivery in session.scalars(
            select(OutboxDelivery)
            .where(
                OutboxDelivery.event_id.in_([event.id for event in events]),
                OutboxDelivery.processed_at.is_(None),
                OutboxDelivery.dead_lettered_at.is_(None),
            )
            .order_by(OutboxDelivery.event_id, OutboxDelivery.consumer)
            .with_for_update()
        ):
            pending_by_event[delivery.event_id].append(delivery)

        for event in events:
            for delivery in pending_by_event[event.id]:
                # A job from an interrupted first send may already have claimed this row.
                if delivery.next_attempt_at is None:
                    enqueue_delivery(session, redis, event, delivery)
            event.dispatched_at = database_now(session)


def dispatch_outbox() -> None:
    job = get_current_job()
    if job is None:
        raise RuntimeError("Dispatch the outbox from an RQ worker job.")
    engine = create_database_engine(Settings().postgres_url(), connect_timeout=2)
    try:
        dispatch_pending(create_session_factory(engine), job.connection)
    finally:
        engine.dispose()


def run_consumer(event_id: str, consumer: str, attempt: int) -> bool:
    engine = create_database_engine(Settings().postgres_url(), connect_timeout=2)
    try:
        return consume_once(
            create_session_factory(engine), UUID(event_id), consumer, attempt
        )
    finally:
        engine.dispose()
