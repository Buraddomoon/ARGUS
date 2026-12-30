"""PostgreSQL state for outbox events and their consumer deliveries."""

from datetime import datetime
from uuid import UUID

from pydantic import JsonValue
from sqlalchemy import (
    TIMESTAMP,
    BigInteger,
    ForeignKey,
    Identity,
    Index,
    String,
    func,
    select,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, Session, mapped_column

from argus_server.database.base import Base, UUIDPrimaryKeyMixin


class OutboxEvent(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "outbox_event"
    __table_args__ = (
        Index("ix_outbox_event_recorded_order", "recorded_order", unique=True),
        Index(
            "ix_outbox_event_undispatched",
            "recorded_order",
            postgresql_where=text("dispatched_at IS NULL"),
        ),
    )

    type: Mapped[str] = mapped_column(String(100))
    aggregate: Mapped[str] = mapped_column(String(255))
    version: Mapped[int]
    occurred_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), server_default=func.clock_timestamp()
    )
    payload: Mapped[dict[str, JsonValue]] = mapped_column(JSONB)
    recorded_order: Mapped[int] = mapped_column(BigInteger, Identity(always=True))
    dispatched_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    attempts: Mapped[int] = mapped_column(server_default=text("0"))


class OutboxDelivery(Base):
    __tablename__ = "outbox_delivery"
    __table_args__ = (
        Index(
            "ix_outbox_delivery_due",
            "next_attempt_at",
            postgresql_where=text("processed_at IS NULL AND dead_lettered_at IS NULL"),
        ),
        Index(
            "ix_outbox_delivery_retry_metrics",
            "event_id",
            postgresql_where=text("attempts > 1 OR dead_lettered_at IS NOT NULL"),
        ),
    )

    event_id: Mapped[UUID] = mapped_column(
        ForeignKey("outbox_event.id", ondelete="CASCADE"), primary_key=True
    )
    consumer: Mapped[str] = mapped_column(String(100), primary_key=True)
    queue: Mapped[str] = mapped_column(String(20))
    attempts: Mapped[int] = mapped_column(server_default=text("0"))
    dispatched_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    next_attempt_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    processed_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    dead_lettered_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))

    @property
    def pending(self) -> bool:
        return self.processed_at is None and self.dead_lettered_at is None


def database_now(session: Session) -> datetime:
    return session.execute(
        select(func.clock_timestamp(type_=TIMESTAMP(timezone=True)))
    ).scalar_one()
