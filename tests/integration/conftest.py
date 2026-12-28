"""Disposable PostgreSQL databases for integration tests."""

from collections.abc import Iterator
from os import environ
from pathlib import Path
from uuid import uuid4

import pytest
from alembic.config import Config
from argus_server.database.session import create_database_engine
from sqlalchemy import Engine, make_url, text

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def database_engine() -> Iterator[Engine]:
    url = environ.get("ARGUS_TEST_DATABASE_URL")
    if not url:
        pytest.skip(
            "Set ARGUS_TEST_DATABASE_URL to the disposable Compose PostgreSQL server."
        )

    admin_url = make_url(url)
    database_name = f"argus_test_{uuid4().hex}"
    admin_engine = create_database_engine(admin_url)
    try:
        with admin_engine.connect().execution_options(
            isolation_level="AUTOCOMMIT"
        ) as connection:
            connection.execute(text(f"CREATE DATABASE {database_name}"))
            try:
                # A database-level default exposes whether ARGUS configures UTC at connection time.
                connection.execute(
                    text(
                        f"ALTER DATABASE {database_name} SET timezone TO 'Pacific/Auckland'"
                    )
                )
                engine = create_database_engine(admin_url.set(database=database_name))
                try:
                    yield engine
                finally:
                    engine.dispose()
            finally:
                connection.execute(text(f"DROP DATABASE {database_name}"))
    finally:
        admin_engine.dispose()


@pytest.fixture
def migration_config() -> Config:
    return Config(str(ROOT / "alembic.ini"))
