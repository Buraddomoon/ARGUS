"""Verify the shared outbox with real PostgreSQL, Redis and RQ workers."""

from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from multiprocessing import get_context
from os import environ, getpid, kill
from signal import SIGKILL
from uuid import uuid7

import pytest
from alembic import command
from alembic.config import Config
from argus_server.app import create_app
from argus_server.database.session import create_session_factory
from argus_server.modules.outbox import jobs
from argus_server.modules.outbox.jobs import dispatch_pending
from argus_server.modules.outbox.repository import OutboxDelivery, OutboxEvent
from argus_server.modules.outbox.service import (
    MAX_ATTEMPTS,
    EventEnvelope,
    OutboxConsumer,
    OutboxPublisher,
    RecordedEvent,
)
from argus_server.outbox_consumers import CONSUMERS
from argus_server.queues import DEFAULT_QUEUE
from argus_server.worker import ArgusWorker
from fastapi.testclient import TestClient
from prometheus_client.parser import text_string_to_metric_families
from redis import Redis
from rq import Queue, SimpleWorker
from rq.worker import BaseWorker
from sqlalchemy import Engine, func, inspect, select, text, update
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

pytestmark = pytest.mark.integration

EVENT_TYPE = "test.changed"
OBSERVED = datetime(2026, 12, 16, 12, tzinfo=UTC)
OUTBOX_REVISION = "0002_transactional_outbox"
PREVIOUS_REVISION = "0001_database_foundation"


@pytest.fixture
def redis_server() -> Iterator[Redis]:
    url = environ.get("ARGUS_TEST_REDIS_URL")
    if not url:
        pytest.skip("Set ARGUS_TEST_REDIS_URL to disposable Compose Redis.")
    with Redis.from_url(url) as redis:
        assert redis.dbsize() == 0, (
            "Use a dedicated empty Redis database for this suite."
        )
        try:
            yield redis
        finally:
            if keys := list(redis.scan_iter()):
                redis.delete(*keys)


@pytest.fixture
def sessions(
    database_engine: Engine, migration_config: Config, monkeypatch: pytest.MonkeyPatch
) -> sessionmaker[Session]:
    with database_engine.connect() as connection:
        migration_config.attributes["connection"] = connection
        command.upgrade(migration_config, "head")
        with connection.begin():
            connection.execute(text("CREATE TABLE business_change (state text)"))
            connection.execute(
                text("CREATE TABLE applied (consumer text, event_id uuid, value text)")
            )
    monkeypatch.setenv(
        "ARGUS_DATABASE_URL", database_engine.url.render_as_string(hide_password=False)
    )
    return create_session_factory(database_engine)


def envelope(value: str, occurred_at: datetime = OBSERVED) -> EventEnvelope:
    return EventEnvelope(
        id=uuid7(),
        type=EVENT_TYPE,
        aggregate="test:aggregate",
        version=1,
        occurred_at=occurred_at,
        payload={"value": value},
    )


def record_effect(session: Session, event: RecordedEvent, consumer: str) -> None:
    session.execute(
        text("INSERT INTO applied VALUES (:consumer, :event_id, :value)"),
        {
            "consumer": consumer,
            "event_id": event.envelope.id,
            "value": event.envelope.payload["value"],
        },
    )


def record_probe(session: Session, event: RecordedEvent) -> None:
    record_effect(session, event, "probe")


def drain(redis: Redis, worker_class: type[BaseWorker] = SimpleWorker) -> None:
    worker = worker_class([DEFAULT_QUEUE], connection=redis, log_job_description=False)
    assert worker.work(burst=True)


def simulate_elapsed_lease(sessions: sessionmaker[Session]) -> None:
    with sessions.begin() as session:
        session.execute(
            update(OutboxDelivery)
            .where(
                OutboxDelivery.processed_at.is_(None),
                OutboxDelivery.dead_lettered_at.is_(None),
            )
            .values(next_attempt_at=func.clock_timestamp() - timedelta(seconds=1))
        )


def metrics() -> dict[tuple[str, str], float]:
    with TestClient(create_app()) as client:
        result = client.get("/metrics")
    assert result.status_code == 200
    return {
        (sample.name, sample.labels.get("type", "")): sample.value
        for family in text_string_to_metric_families(result.text)
        for sample in family.samples
    }


def test_outbox_upgrade_downgrade(
    database_engine: Engine, migration_config: Config
) -> None:
    with database_engine.connect() as connection:
        migration_config.attributes["connection"] = connection
        command.upgrade(migration_config, PREVIOUS_REVISION)
        with connection.begin():
            assert not inspect(connection).has_table("outbox_event")
        command.upgrade(migration_config, OUTBOX_REVISION)
        with connection.begin():
            assert inspect(connection).has_table("outbox_event")
            assert inspect(connection).has_table("outbox_delivery")
            connection.execute(
                text(
                    """
                    INSERT INTO outbox_event (type, aggregate, version, occurred_at, payload)
                    VALUES ('test.changed', 'test:existing', 1, now(), '{}')
                    """
                )
            )
        command.upgrade(migration_config, "head")
        command.check(migration_config)
        index_name = "ix_outbox_delivery_retry_metrics"
        with connection.begin():
            assert index_name in {
                index["name"]
                for index in inspect(connection).get_indexes("outbox_delivery")
            }
        command.downgrade(migration_config, OUTBOX_REVISION)
        with connection.begin():
            assert index_name not in {
                index["name"]
                for index in inspect(connection).get_indexes("outbox_delivery")
            }
            assert connection.scalar(text("SELECT count(*) FROM outbox_event")) == 1
        command.downgrade(migration_config, PREVIOUS_REVISION)
        with connection.begin():
            assert not inspect(connection).has_table("outbox_event")
            assert not inspect(connection).has_table("outbox_delivery")
            assert connection.scalar(
                text("SELECT to_regprocedure('public.argus_reject_history_mutation()')")
            )
        command.upgrade(migration_config, "head")


def test_publish_commits_and_rolls_back_with_business_change(
    sessions: sessionmaker[Session],
    redis_server: Redis,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(
        CONSUMERS,
        "probe",
        OutboxConsumer(event_types=frozenset({EVENT_TYPE}), handler=record_probe),
    )
    monkeypatch.setitem(CONSUMERS, "other_probe", CONSUMERS["probe"])
    rolled_back = envelope("rolled back")
    committed = envelope("committed")
    with sessions() as session:
        session.execute(text("INSERT INTO business_change VALUES ('rolled back')"))
        OutboxPublisher(session).publish(rolled_back)
        assert session.get(OutboxEvent, rolled_back.id) is not None
        with sessions() as observer:
            assert observer.get(OutboxEvent, rolled_back.id) is None
            assert observer.scalar(text("SELECT count(*) FROM business_change")) == 0
        session.rollback()
    with sessions.begin() as session:
        session.execute(text("INSERT INTO business_change VALUES ('committed')"))
        OutboxPublisher(session).publish(committed)

    with sessions.begin() as session:
        assert session.scalars(text("SELECT state FROM business_change")).all() == [
            "committed"
        ]
        assert session.scalars(select(OutboxEvent.id)).all() == [committed.id]
        assert (
            session.scalars(select(OutboxDelivery.event_id)).all() == [committed.id] * 2
        )
        session.execute(
            update(OutboxEvent).values(
                created_at=func.clock_timestamp() - timedelta(seconds=5)
            )
        )

    samples = metrics()
    assert samples[("argus_outbox_pending_events", "")] == 1
    assert samples[("argus_outbox_oldest_event_age_seconds", "")] >= 5
    dispatch_pending(sessions, redis_server)
    assert metrics()[("argus_outbox_pending_events", "")] == 1
    drain(redis_server)
    samples = metrics()
    assert samples[("argus_outbox_pending_events", "")] == 0
    assert samples[("argus_outbox_oldest_event_age_seconds", "")] == 0
    assert samples[("argus_outbox_retries_total", EVENT_TYPE)] == 0
    assert samples[("argus_outbox_dead_letters_total", EVENT_TYPE)] == 0

    with sessions.begin() as session:
        publisher = OutboxPublisher(session)
        publisher.publish(replace(envelope("no subscribers"), type="test.unsubscribed"))
    assert metrics()[("argus_outbox_pending_events", "")] == 1
    dispatch_pending(sessions, redis_server)
    assert metrics()[("argus_outbox_pending_events", "")] == 0


def test_crash_after_enqueue_redelivers_and_consumer_applies_once(
    sessions: sessionmaker[Session],
    database_engine: Engine,
    redis_server: Redis,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(
        CONSUMERS,
        "probe",
        OutboxConsumer(event_types=frozenset({EVENT_TYPE}), handler=record_probe),
    )
    event = envelope("published")
    with sessions.begin() as session:
        OutboxPublisher(session).publish(event)

    enqueue = jobs.enqueue_delivery

    def interrupted(
        session: Session, redis: Redis, row: OutboxEvent, delivery: OutboxDelivery
    ) -> None:
        enqueue(session, redis, row, delivery)
        kill(getpid(), SIGKILL)

    def interrupted_dispatch() -> None:
        database_engine.dispose(close=False)
        monkeypatch.setattr(jobs, "enqueue_delivery", interrupted)
        dispatch_pending(sessions, redis_server)

    dispatcher = get_context("fork").Process(target=interrupted_dispatch)
    dispatcher.start()
    try:
        dispatcher.join(timeout=10)
        assert dispatcher.exitcode == -SIGKILL
    finally:
        if dispatcher.is_alive():
            dispatcher.kill()
            dispatcher.join()
        dispatcher.close()

    queue = Queue(DEFAULT_QUEUE, connection=redis_server)
    assert len(queue) == 1
    with sessions() as session:
        assert session.get_one(OutboxEvent, event.id).dispatched_at is None
    dispatch_pending(sessions, redis_server)
    assert [job.args for job in queue.get_jobs()] == [(str(event.id), "probe", 1)] * 2

    drain(redis_server)
    with sessions() as session:
        assert session.scalars(text("SELECT event_id FROM applied")).all() == [event.id]
        assert session.get_one(OutboxDelivery, (event.id, "probe")).attempts == 1


def test_killed_consumer_rolls_back_and_recovers_on_restart(
    sessions: sessionmaker[Session],
    redis_server: Redis,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def crash_after_effect(session: Session, event: RecordedEvent) -> None:
        record_probe(session, event)
        kill(getpid(), SIGKILL)

    consumer = OutboxConsumer(
        event_types=frozenset({EVENT_TYPE}), handler=crash_after_effect
    )
    monkeypatch.setitem(CONSUMERS, "probe", consumer)
    event = envelope("recover")
    with sessions.begin() as session:
        OutboxPublisher(session).publish(event)
    dispatch_pending(sessions, redis_server)
    drain(redis_server, ArgusWorker)
    with sessions() as session:
        assert session.scalar(text("SELECT count(*) FROM applied")) == 0
        delivery = session.get_one(OutboxDelivery, (event.id, "probe"))
        assert delivery.attempts == 1 and delivery.pending
    dispatch_pending(sessions, redis_server)
    assert len(Queue(DEFAULT_QUEUE, connection=redis_server)) == 0

    simulate_elapsed_lease(sessions)
    monkeypatch.setitem(CONSUMERS, "probe", replace(consumer, handler=record_probe))
    dispatch_pending(sessions, redis_server)
    drain(redis_server, ArgusWorker)
    with sessions() as session:
        assert session.scalars(text("SELECT event_id FROM applied")).all() == [event.id]
        delivery = session.get_one(OutboxDelivery, (event.id, "probe"))
        assert delivery.attempts == 2 and delivery.processed_at is not None


def test_consumer_retry_isolation_and_dead_letter(
    sessions: sessionmaker[Session],
    redis_server: Redis,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def reject(session: Session, event: RecordedEvent) -> None:
        record_effect(session, event, "failing")
        raise ValueError("test failure")

    event_types = frozenset({EVENT_TYPE})
    monkeypatch.setitem(
        CONSUMERS,
        "probe",
        OutboxConsumer(event_types=event_types, handler=record_probe),
    )
    monkeypatch.setitem(
        CONSUMERS, "failing", OutboxConsumer(event_types=event_types, handler=reject)
    )
    event = envelope("partial failure")
    with sessions.begin() as session:
        OutboxPublisher(session).publish(event)
    dispatch_pending(sessions, redis_server)
    drain(redis_server)
    queue = Queue(DEFAULT_QUEUE, connection=redis_server)
    for attempt in range(2, MAX_ATTEMPTS + 1):
        with sessions() as session:
            delivery = session.get_one(OutboxDelivery, (event.id, "failing"))
            assert delivery.attempts == attempt - 1
            assert delivery.next_attempt_at is not None
            assert delivery.next_attempt_at > datetime.now(UTC)
        dispatch_pending(sessions, redis_server)
        assert len(queue) == 0
        simulate_elapsed_lease(sessions)
        dispatch_pending(sessions, redis_server)
        assert [job.args for job in queue.get_jobs()] == [
            (str(event.id), "failing", attempt)
        ]
        drain(redis_server)

    with sessions() as session:
        assert session.scalars(text("SELECT consumer FROM applied")).all() == ["probe"]
        successful = session.get_one(OutboxDelivery, (event.id, "probe"))
        failed = session.get_one(OutboxDelivery, (event.id, "failing"))
        assert successful.attempts == 1 and successful.processed_at is not None
        assert failed.attempts == MAX_ATTEMPTS and failed.dead_lettered_at is not None
        assert session.get_one(OutboxEvent, event.id).attempts == MAX_ATTEMPTS + 1
    simulate_elapsed_lease(sessions)
    dispatch_pending(sessions, redis_server)
    assert len(queue) == 0
    samples = metrics()
    assert samples[("argus_outbox_pending_events", "")] == 0
    assert samples[("argus_outbox_retries_total", EVENT_TYPE)] == MAX_ATTEMPTS - 1
    assert samples[("argus_outbox_dead_letters_total", EVENT_TYPE)] == 1


def test_dispatch_creation_order_and_apply_by_business_time(
    sessions: sessionmaker[Session],
    redis_server: Redis,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def project(session: Session, event: RecordedEvent) -> None:
        observed_at, recorded_order = event.business_order
        record_probe(session, event)
        session.execute(
            text(
                """
                INSERT INTO projection VALUES (:aggregate, :state, :observed_at, :recorded_order)
                ON CONFLICT (aggregate) DO UPDATE
                    SET state = excluded.state,
                        observed_at = excluded.observed_at,
                        recorded_order = excluded.recorded_order
                    WHERE (excluded.observed_at, excluded.recorded_order)
                        > (projection.observed_at, projection.recorded_order)
                """
            ),
            {
                "aggregate": event.envelope.aggregate,
                "state": event.envelope.payload["value"],
                "observed_at": observed_at,
                "recorded_order": recorded_order,
            },
        )

    monkeypatch.setitem(
        CONSUMERS,
        "probe",
        OutboxConsumer(event_types=frozenset({EVENT_TYPE}), handler=project),
    )
    events = [
        envelope("first"),
        envelope("same business time, later recorded"),
        envelope("late observation", OBSERVED - timedelta(days=1)),
    ]
    with sessions.begin() as session:
        session.execute(
            text(
                """
                CREATE TABLE projection (
                    aggregate text PRIMARY KEY, state text,
                    observed_at timestamptz, recorded_order bigint
                )
                """
            )
        )
        OutboxPublisher(session).publish(events[0])
        # A second transaction cannot create a later event for this aggregate
        # while the earlier insert is still invisible to the dispatcher.
        with sessions() as concurrent:
            concurrent.execute(text("SET LOCAL lock_timeout = '100ms'"))
            with pytest.raises(OperationalError, match="lock timeout"):
                OutboxPublisher(concurrent).publish(events[1])

    with sessions.begin() as session:
        publisher = OutboxPublisher(session)
        for event in events[1:]:
            publisher.publish(event)

    dispatch_pending(sessions, redis_server)
    queue = Queue(DEFAULT_QUEUE, connection=redis_server)
    assert [job.args for job in queue.get_jobs()] == [
        (str(event.id), "probe", 1) for event in events
    ]
    drain(redis_server)
    with sessions() as session:
        assert (
            session.scalar(text("SELECT state FROM projection"))
            == events[1].payload["value"]
        )
        assert session.scalar(text("SELECT count(*) FROM applied")) == len(events)
