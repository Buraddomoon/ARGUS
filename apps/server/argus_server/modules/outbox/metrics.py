"""Expose outbox metrics from PostgreSQL across worker restarts."""

from collections.abc import Iterator

from prometheus_client.core import CounterMetricFamily, GaugeMetricFamily, Metric
from sqlalchemy import Engine, func, literal_column, or_, select, union
from sqlalchemy.exc import OperationalError, ProgrammingError
from sqlalchemy.orm import Session

from argus_server.modules.outbox.repository import (
    OutboxDelivery,
    OutboxEvent,
    database_now,
)
from argus_server.modules.outbox.service import registered_consumers


class OutboxMetrics:
    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def collect(self) -> Iterator[Metric]:
        # Collect IDs from the partial indexes and count each event once, even
        # when it is undispatched and already has multiple unfinished deliveries.
        pending = union(
            select(OutboxEvent.id.label("event_id")).where(
                OutboxEvent.dispatched_at.is_(None)
            ),
            select(OutboxDelivery.event_id).where(
                OutboxDelivery.processed_at.is_(None),
                OutboxDelivery.dead_lettered_at.is_(None),
            ),
        ).subquery()
        try:
            with Session(self.engine) as session:
                count, oldest = session.execute(
                    select(func.count(), func.min(OutboxEvent.created_at))
                    .select_from(pending)
                    .join(OutboxEvent, OutboxEvent.id == pending.c.event_id)
                ).one()
                now = database_now(session)
                by_type = session.execute(
                    select(
                        OutboxEvent.type,
                        func.sum(func.greatest(OutboxDelivery.attempts - 1, 0)),
                        func.count(OutboxDelivery.dead_lettered_at),
                    )
                    .join_from(OutboxDelivery, OutboxEvent)
                    .where(
                        or_(
                            # A literal keeps the partial index usable with prepared plans.
                            OutboxDelivery.attempts > literal_column("1"),
                            OutboxDelivery.dead_lettered_at.is_not(None),
                        )
                    )
                    .group_by(OutboxEvent.type)
                ).all()
        except OperationalError, ProgrammingError:
            # Keep other collectors available during a database outage or migration.
            return

        retry_metric = CounterMetricFamily(
            "argus_outbox_retries",
            "Consumer attempts after the initial attempt, by event type",
            labels=["type"],
        )
        dead_letter_metric = CounterMetricFamily(
            "argus_outbox_dead_letters",
            "Consumer deliveries that exhausted their attempts, by event type",
            labels=["type"],
        )
        configured_types = {
            event_type
            for consumer in registered_consumers().values()
            for event_type in consumer.event_types
        }
        for event_type, retries, dead_letters in by_type:
            configured_types.discard(event_type)
            retry_metric.add_metric([event_type], retries)
            dead_letter_metric.add_metric([event_type], dead_letters)
        for event_type in sorted(configured_types):
            retry_metric.add_metric([event_type], 0)
            dead_letter_metric.add_metric([event_type], 0)

        yield GaugeMetricFamily(
            "argus_outbox_pending_events",
            "Outbox events with undispatched or unfinished deliveries",
            value=count,
        )
        yield GaugeMetricFamily(
            "argus_outbox_oldest_event_age_seconds",
            "Age of the oldest pending outbox event",
            value=max(0, (now - oldest).total_seconds()) if oldest else 0,
        )
        yield retry_metric
        yield dead_letter_metric
