"""Exercise migration history and database conventions against real PostgreSQL."""

from datetime import UTC, datetime, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

import pytest
from alembic import command
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.operations import Operations
from argus_server.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from argus_server.database.migration_helpers import (
    create_insert_only_trigger,
    drop_insert_only_trigger,
)
from argus_server.database.session import create_session_factory
from sqlalchemy import (
    CheckConstraint,
    Column,
    Engine,
    ForeignKey,
    Index,
    MetaData,
    Table,
    Text,
    inspect,
    text,
)
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

pytestmark = pytest.mark.integration

INITIAL_REVISION = "0001_database_foundation"


class ProbeBase(DeclarativeBase):
    metadata = MetaData(naming_convention=Base.metadata.naming_convention)


class Record(UUIDPrimaryKeyMixin, TimestampMixin, ProbeBase):
    __tablename__ = "record"
    __table_args__ = (
        CheckConstraint("state IN ('open', 'closed')", name="state_values"),
        Index(None, "state", "label"),
    )

    label: Mapped[str] = mapped_column(Text, unique=True)
    state: Mapped[str] = mapped_column(Text)
    parent_id: Mapped[UUID | None] = mapped_column(ForeignKey("record.id"))


def test_migration_from_empty_and_previous_revision(
    database_engine: Engine, migration_config: Config
) -> None:
    with database_engine.connect() as connection:
        migration_config.attributes["connection"] = connection
        assert not inspect(connection).has_table("alembic_version")
        connection.rollback()

        command.upgrade(migration_config, "head")
        with connection.begin():
            assert (
                MigrationContext.configure(connection).get_current_revision()
                == INITIAL_REVISION
            )
            assert connection.scalar(
                text(
                    "SELECT to_regprocedure('public.argus_reject_history_mutation()') IS NOT NULL"
                )
            )

        # The first revision's predecessor is the Alembic base.
        command.downgrade(migration_config, "base")
        with connection.begin():
            assert MigrationContext.configure(connection).get_current_revision() is None
            assert connection.scalar(
                text(
                    "SELECT to_regprocedure('public.argus_reject_history_mutation()') IS NULL"
                )
            )

        command.upgrade(migration_config, "head")
        with connection.begin():
            assert (
                MigrationContext.configure(connection).get_current_revision()
                == INITIAL_REVISION
            )
            assert connection.scalar(
                text(
                    "SELECT to_regprocedure('public.argus_reject_history_mutation()') IS NOT NULL"
                )
            )


def test_model_conventions_and_utc_round_trip(database_engine: Engine) -> None:
    ProbeBase.metadata.create_all(database_engine)
    inspector = inspect(database_engine)
    assert inspector.get_pk_constraint("record")["name"] == "pk_record"
    assert {
        constraint["name"] for constraint in inspector.get_unique_constraints("record")
    } == {"uq_record_label"}
    assert {
        constraint["name"] for constraint in inspector.get_check_constraints("record")
    } == {"ck_record_state_values"}
    assert {
        constraint["name"] for constraint in inspector.get_foreign_keys("record")
    } == {"fk_record_parent_id_record"}
    assert "ix_record_state_label" in {
        index["name"] for index in inspector.get_indexes("record")
    }

    sessions = create_session_factory(database_engine)
    observed_at = datetime(2026, 12, 16, 10, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
    with sessions.begin() as session:
        assert session.scalar(text("SHOW TIME ZONE")) == "UTC"
        default_time = Record(label="defaults", state="open")
        record = Record(
            label="timestamp round trip",
            state="open",
            created_at=observed_at,
            updated_at=observed_at,
        )
        session.add_all([default_time, record])
        session.flush()
        assert default_time.id.version == 7
        assert default_time.created_at == default_time.updated_at
        assert default_time.created_at.utcoffset() == timedelta(0)
        record_id = record.id

    with sessions.begin() as session:
        stored = session.get_one(Record, record_id)
        assert stored.created_at.utcoffset() == timedelta(0)
        assert stored.created_at == observed_at.astimezone(UTC)
        assert stored.created_at.astimezone(ZoneInfo("America/Sao_Paulo")).hour == 10
        assert stored.created_at.astimezone(ZoneInfo("Asia/Tokyo")).hour == 22
        assert stored.updated_at == stored.created_at
        stored.state = "closed"

    with sessions() as session:
        stored = session.get_one(Record, record_id)
        assert stored.updated_at.utcoffset() == timedelta(0)
        assert stored.updated_at > stored.created_at


def test_insert_only_trigger(database_engine: Engine, migration_config: Config) -> None:
    history = Table("Test % history", MetaData(), Column("note", Text, nullable=False))

    with database_engine.begin() as connection:
        migration_config.attributes["connection"] = connection
        command.upgrade(migration_config, "head")
        history.create(connection)
        with Operations.context(MigrationContext.configure(connection)):
            create_insert_only_trigger(history.name)

    with database_engine.begin() as connection:
        connection.execute(history.insert().values(note="inserted"))
        statements = (
            ("UPDATE", history.update().values(note="changed")),
            ("DELETE", history.delete()),
            ("TRUNCATE", text('TRUNCATE TABLE public."Test % history"')),
        )
        for operation, statement in statements:
            with (
                pytest.raises(DBAPIError, match=rf"is insert-only \({operation}\)"),
                connection.begin_nested(),
            ):
                connection.execute(statement)

        assert connection.scalar(history.select()) == "inserted"
        with Operations.context(MigrationContext.configure(connection)):
            drop_insert_only_trigger(history.name)
        connection.execute(history.delete())
        assert connection.scalar(history.select()) is None
