"""Run versioned migrations against the shared ARGUS metadata."""

from alembic import context
from argus_server.database import idempotency  # noqa: F401 (register model metadata)
from argus_server.database.base import Base
from argus_server.database.session import create_database_engine, database_url_from_env
from argus_server.modules.outbox import repository  # noqa: F401 (register model metadata)
from sqlalchemy import Connection


def run_online(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations() -> None:
    if context.is_offline_mode():
        context.configure(
            dialect_name="postgresql",
            dialect_opts={"paramstyle": "named"},
            target_metadata=Base.metadata,
            literal_binds=True,
        )
        with context.begin_transaction():
            context.run_migrations()
        return

    connection = context.config.attributes.get("connection")
    if connection is not None:
        run_online(connection)
        return

    engine = create_database_engine(database_url_from_env())
    try:
        with engine.connect() as connection:
            run_online(connection)
    finally:
        engine.dispose()


run_migrations()
