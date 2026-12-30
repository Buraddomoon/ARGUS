"""Durable receipts committed with the resource created by an idempotent request."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import TIMESTAMP, LargeBinary, SmallInteger, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from argus_server.database.base import Base


class IdempotencyReceipt(Base):
    __tablename__ = "idempotency_receipt"

    scope_digest: Mapped[bytes] = mapped_column(LargeBinary, primary_key=True)
    body_digest: Mapped[bytes] = mapped_column(LargeBinary)
    resource_id: Mapped[UUID] = mapped_column(Uuid)
    status_code: Mapped[int] = mapped_column(SmallInteger)
    location: Mapped[str] = mapped_column(Text)
    original_body: Mapped[str | None] = mapped_column(Text)
    replay_until: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True))
