"""Expose outbox metrics from PostgreSQL across worker restarts."""

from collections.abc import Iterator

from prometheus_client.core import CounterMetricFamily, GaugeMetricFamily, Metric
from sqlalchemy import Engine, func, or_, select
from sqlalchemy.exc import OperationalError, ProgrammingError
from sqlalchemy.orm import Session

from argus_server.modules.outbox.repository import (
    OutboxDelivery,
    OutboxEvent,
    database_now,
)


class OutboxMetrics:
    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def collect(self) -> Iterator[Metric]:
        pending = (
            select(OutboxDelivery.event_id)
            .where(
                OutboxDelivery.event_id == OutboxEvent.id,
                OutboxDelivery.processed_at.is_(None),
                OutboxDelivery.dead_lettered_at.is_(None),
            )
            .exists()
        )
        try:
            with Session(self.engine) as session:
                count, oldest = session.execute(
                    select(func.count(), func.min(OutboxEvent.created_at)).where(
                        or_(OutboxEvent.dispatched_at.is_(None), pending)
                    )
                ).one()
                now = database_now(session)
                by_type = session.execute(
                    select(
                        OutboxEvent.type,
                        func.sum(func.greatest(OutboxDelivery.attempts - 1, 0)),
                        func.count(OutboxDelivery.dead_lettered_at),
                    )
                    .join(OutboxDelivery)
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
        for event_type, retries, dead_letters in by_type:
            retry_metric.add_metric([event_type], retries)
            dead_letter_metric.add_metric([event_type], dead_letters)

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
