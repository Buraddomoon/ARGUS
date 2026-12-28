"""Engine and session factory shared by application entrypoints and Alembic."""

from os import environ

from sqlalchemy import URL, Engine, create_engine, make_url
from sqlalchemy.orm import Session, sessionmaker


def database_url_from_env() -> str:
    url = environ.get("ARGUS_DATABASE_URL")
    if not url:
        raise RuntimeError("Set ARGUS_DATABASE_URL to a PostgreSQL connection URL.")
    return url


def create_database_engine(
    url: str | URL, *, connect_timeout: int | None = None
) -> Engine:
    database_url = make_url(url)
    if database_url.drivername == "postgresql":
        database_url = database_url.set(drivername="postgresql+psycopg")
    if database_url.drivername != "postgresql+psycopg":
        raise ValueError("ARGUS requires a postgresql+psycopg connection URL.")

    connect_args: dict[str, str | int] = {"options": "-c timezone=UTC"}
    if connect_timeout is not None:
        connect_args["connect_timeout"] = connect_timeout

    return create_engine(
        database_url,
        connect_args=connect_args,
        pool_pre_ping=True,
        hide_parameters=True,
    )


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Create sessions whose transactions are owned by the calling service."""

    return sessionmaker(engine)
