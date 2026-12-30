"""Check consumer outcomes with in-memory rows and a controlled clock."""

from datetime import UTC, datetime, timedelta
from unittest.mock import create_autospec
from uuid import uuid7

import pytest
from argus_server.modules.outbox import service
from argus_server.modules.outbox.repository import OutboxDelivery, OutboxEvent
from sqlalchemy.orm import Session, sessionmaker


@pytest.mark.parametrize(
    ("previous_attempts", "handler_succeeds"),
    [(0, True), (0, False), (service.MAX_ATTEMPTS - 1, False)],
)
def test_consumer_records_success_retry_or_dead_letter(
    monkeypatch: pytest.MonkeyPatch, previous_attempts: int, handler_succeeds: bool
) -> None:
    event_id = uuid7()
    now = datetime(2026, 12, 16, tzinfo=UTC)
    event = OutboxEvent(
        id=event_id,
        type="test.changed",
        aggregate="test:1",
        version=1,
        occurred_at=now,
        payload={"status": "updated"},
        recorded_order=1,
    )
    delivery = OutboxDelivery(
        event_id=event_id, consumer="test", attempts=previous_attempts
    )
    sessions = create_autospec(sessionmaker, instance=True)
    session = create_autospec(Session, instance=True)
    sessions.begin.return_value.__enter__.return_value = session
    session.get.return_value = delivery
    session.get_one.side_effect = [delivery, event]
    handler = create_autospec(lambda session, event: None)
    if not handler_succeeds:
        handler.side_effect = RuntimeError("test failure")
    monkeypatch.setattr(service, "database_now", lambda _: now)
    monkeypatch.setattr(
        service,
        "registered_consumers",
        lambda: {
            "test": service.OutboxConsumer(
                event_types=frozenset({event.type}), handler=handler
            )
        },
    )

    attempt = previous_attempts + 1
    assert service.consume_once(sessions, event_id, "test", attempt) is handler_succeeds

    assert delivery.attempts == attempt
    handler.assert_called_once_with(
        session,
        service.RecordedEvent(
            service.EventEnvelope(
                id=event_id,
                type=event.type,
                aggregate=event.aggregate,
                version=event.version,
                occurred_at=now,
                payload=event.payload,
            ),
            recorded_order=1,
        ),
    )
    assert delivery.processed_at == (now if handler_succeeds else None)
    assert delivery.dead_lettered_at == (
        now if attempt == service.MAX_ATTEMPTS else None
    )
    if not handler_succeeds and attempt < service.MAX_ATTEMPTS:
        assert delivery.next_attempt_at == now + timedelta(seconds=2)
