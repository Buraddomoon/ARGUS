"""Durable receipts committed with the resource created by an idempotent request."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    TIMESTAMP,
    Index,
    LargeBinary,
    SmallInteger,
    Text,
    Uuid,
    func,
    select,
    text,
    update,
)
from sqlalchemy.orm import Mapped, mapped_column

from argus_server.database.base import Base
from argus_server.database.session import create_database_engine, create_session_factory
from argus_server.settings import Settings

SNAPSHOT_CLEANUP_JOB = "argus-idempotency-snapshot-cleanup"
SNAPSHOT_CLEANUP_BATCH = 5000


class IdempotencyReceipt(Base):
    __tablename__ = "idempotency_receipt"
    __table_args__ = (
        Index(
            "ix_idempotency_receipt_snapshot_expiry",
            "replay_until",
            postgresql_where=text("original_body IS NOT NULL"),
        ),
    )

    scope_digest: Mapped[bytes] = mapped_column(LargeBinary, primary_key=True)
    body_digest: Mapped[bytes] = mapped_column(LargeBinary)
    resource_id: Mapped[UUID] = mapped_column(Uuid)
    status_code: Mapped[int] = mapped_column(SmallInteger)
    location: Mapped[str] = mapped_column(Text)
    original_body: Mapped[str | None] = mapped_column(Text)
    replay_until: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True))


def purge_expired_idempotency_snapshots() -> None:
    """Drop one batch of expired bodies while keeping their replay receipts."""
    engine = create_database_engine(Settings().postgres_url(), connect_timeout=2)
    try:
        with create_session_factory(engine).begin() as session:
            expired = (
                select(IdempotencyReceipt.scope_digest)
                .where(
                    IdempotencyReceipt.original_body.is_not(None),
                    IdempotencyReceipt.replay_until <= func.statement_timestamp(),
                )
                .order_by(IdempotencyReceipt.replay_until)
                .limit(SNAPSHOT_CLEANUP_BATCH)
                .with_for_update(skip_locked=True)
            )
            session.execute(
                update(IdempotencyReceipt)
                .where(IdempotencyReceipt.scope_digest.in_(expired))
                .values(original_body=None)
            )
    finally:
        engine.dispose()
